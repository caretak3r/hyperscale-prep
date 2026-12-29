package soc

import "crypto/rand"

import (
	"bufio"
	"context"
	"crypto/ed25519"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

const Genesis = "0000000000000000000000000000000000000000000000000000000000000000"

type CheckFunc func(ctx context.Context, user, relation, object string) (bool, error)

type AuditEntry struct {
	Seq      int    `json:"seq"`
	Time     string `json:"time"`
	TraceID  string `json:"trace_id"`
	SPIFFEID string `json:"spiffe_id"`
	Tenant   string `json:"tenant"`
	Tool     string `json:"tool"`
	ArgsHash string `json:"args_sha256"`
	Decision string `json:"decision"`
	Detail   string `json:"detail,omitempty"`
	Approver string `json:"hitl_approver,omitempty"`
	PrevHash string `json:"prev_hash"`
	Hash     string `json:"entry_hash"`
}

type CheckpointData struct {
	Seq  int    `json:"seq"`
	Hash string `json:"hash"`
}

type Checkpoint = Signed

type Audit struct {
	mu     sync.Mutex
	path   string
	key    ed25519.PrivateKey
	seq    int
	last   string
	broken error
}

func EntryHash(e AuditEntry) string {
	e.Hash = ""
	return Digest(JSON(e))
}

func ReadLines[T any](path string) ([]T, error) {
	f, err := os.Open(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	defer f.Close()
	var out []T
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 64*1024), 1024*1024)
	for sc.Scan() {
		var v T
		if err := json.Unmarshal(sc.Bytes(), &v); err != nil {
			return nil, fmt.Errorf("%s line %d: %w", path, len(out)+1, err)
		}
		out = append(out, v)
	}
	return out, sc.Err()
}

func CheckpointPath(path string) string { return path + ".checkpoints" }

func OpenAudit(path string, key ed25519.PrivateKey) (*Audit, error) {
	if err := os.MkdirAll(filepath.Dir(path), 0700); err != nil {
		return nil, err
	}
	for _, p := range []string{path, CheckpointPath(path)} {
		f, err := os.OpenFile(p, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
		if err != nil {
			return nil, err
		}
		f.Close()
	}
	entries, err := ReadLines[AuditEntry](path)
	if err != nil {
		return nil, err
	}
	a := &Audit{path: path, key: key, last: Genesis}
	if n := len(entries); n > 0 {
		a.seq = entries[n-1].Seq
		a.last = entries[n-1].Hash
	}
	return a, nil
}

func appendLine(path string, v any) error {
	f, err := os.OpenFile(path, os.O_APPEND|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(append(JSON(v), '\n'))
	if err == nil {
		err = f.Sync()
	}
	cerr := f.Close()
	if err != nil {
		return err
	}
	return cerr
}

func (a *Audit) Add(e AuditEntry) error {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.broken != nil {
		return a.broken
	}
	e.Seq = a.seq + 1
	e.Time = time.Now().UTC().Format(time.RFC3339Nano)
	e.PrevHash = a.last
	e.Hash = EntryHash(e)
	err := appendLine(a.path, e)
	if err == nil {
		err = appendLine(CheckpointPath(a.path), Sign(a.key, "checkpoint", CheckpointData{Seq: e.Seq, Hash: e.Hash}))
	}
	if err != nil {
		a.broken = fmt.Errorf("audit log unavailable: %w", err)
		return a.broken
	}
	a.seq, a.last = e.Seq, e.Hash
	return nil
}

func VerifyAuditFile(path string, key ed25519.PublicKey) (int, error) {
	for _, p := range []string{path, CheckpointPath(path)} {
		if _, err := os.Stat(p); err != nil {
			return 0, err
		}
	}
	entries, err := ReadLines[AuditEntry](path)
	if err != nil {
		return 0, err
	}
	cps, err := ReadLines[Checkpoint](CheckpointPath(path))
	if err != nil {
		return 0, err
	}
	if err := VerifyChain(entries, cps, key); err != nil {
		VerifyMetrics(false)
		return len(entries), err
	}
	VerifyMetrics(true)
	return len(entries), nil
}

// AuditSnapshot returns a consistent copy while the gateway is running.
func (a *Audit) Verify(public ed25519.PublicKey) (int, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	return VerifyAuditFile(a.path, public)
}

func WritePrivateCopy(src string, edit func([]string) []string) (string, error) {
	b, err := os.ReadFile(src)
	if err != nil {
		return "", err
	}
	dir, err := os.MkdirTemp("", "audit-copy-")
	if err != nil {
		return "", err
	}
	dst := filepath.Join(dir, "audit.jsonl")
	lines := strings.Split(strings.TrimSuffix(string(b), "\n"), "\n")
	lines = edit(lines)
	if err := os.WriteFile(dst, []byte(strings.Join(lines, "\n")+"\n"), 0600); err != nil {
		return "", err
	}
	cp, err := os.ReadFile(CheckpointPath(src))
	if err != nil {
		return "", err
	}
	return dst, os.WriteFile(CheckpointPath(dst), cp, 0600)
}

func WriteKeyPair(dir, name string) error {
	privPath := filepath.Join(dir, name+".key")
	pubPath := filepath.Join(dir, name+".pub")
	_, e1 := os.Stat(privPath)
	_, e2 := os.Stat(pubPath)
	if e1 == nil && e2 == nil {
		return nil
	}
	if !errors.Is(e1, os.ErrNotExist) || !errors.Is(e2, os.ErrNotExist) {
		return fmt.Errorf("incomplete key pair for %s in %s", name, dir)
	}
	pub, priv, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		return err
	}
	if err := os.WriteFile(privPath, priv, 0600); err != nil {
		return err
	}
	return os.WriteFile(pubPath, pub, 0644)
}

func LoadPrivate(dir, name string) (ed25519.PrivateKey, error) {
	b, err := os.ReadFile(filepath.Join(dir, name+".key"))
	if err != nil {
		return nil, err
	}
	if len(b) != ed25519.PrivateKeySize {
		return nil, fmt.Errorf("invalid private key %s", name)
	}
	return ed25519.PrivateKey(b), nil
}

func LoadPublic(dir, name string) (ed25519.PublicKey, error) {
	b, err := os.ReadFile(filepath.Join(dir, name+".pub"))
	if err != nil {
		return nil, err
	}
	if len(b) != ed25519.PublicKeySize {
		return nil, fmt.Errorf("invalid public key %s", name)
	}
	return ed25519.PublicKey(b), nil
}
