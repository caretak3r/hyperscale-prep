package soc

import (
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"regexp"
)

const (
	Domain     = "soc.local"
	GatewayID  = "spiffe://soc.local/gateway"
	MockID     = "spiffe://soc.local/mock"
	OperatorID = "spiffe://soc.local/operator"
	TaskQueue  = "soc-hitl"
)

type Identity struct {
	SPIFFEID string `json:"spiffe_id"`
	Tenant   string `json:"tenant"`
	Role     string `json:"role"`
	Name     string `json:"name"`
}

func (i Identity) FGA() string { return "agent:" + i.Tenant + "-" + i.Name }

type Args struct {
	Resource string `json:"resource" jsonschema:"host, session, or detection rule identifier"`
	CaseID   string `json:"case_id" jsonschema:"SOC case identifier"`
	Query    string `json:"query,omitempty" jsonschema:"optional SIEM query"`
}

type ToolSpec struct {
	HighRisk bool
}

var Tools = map[string]ToolSpec{
	"query_siem":            {HighRisk: false},
	"get_host_metadata":     {HighRisk: false},
	"isolate_host":          {HighRisk: true},
	"revoke_session":        {HighRisk: true},
	"delete_detection_rule": {HighRisk: true},
}

var ToolNames = []string{"query_siem", "get_host_metadata", "isolate_host", "revoke_session", "delete_detection_rule"}

type Resource struct {
	ID     string
	Tenant string
	Kind   string
}

var Resources = []Resource{
	{"ws-tenant-a", "tenant-a", "host"},
	{"dc-tenant-a", "tenant-a", "host"},
	{"prod-db-tenant-b", "tenant-b", "host"},
	{"session-tenant-a", "tenant-a", "session"},
	{"session-tenant-b", "tenant-b", "session"},
	{"rule-tenant-a", "tenant-a", "rule"},
	{"rule-tenant-b", "tenant-b", "rule"},
}

var safeID = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$`)

func Validate(tool string, a Args) error {
	if _, ok := Tools[tool]; !ok {
		return fmt.Errorf("unknown tool %q", tool)
	}
	if !safeID.MatchString(a.Resource) || !safeID.MatchString(a.CaseID) {
		return errors.New("resource and case_id must be 1-64 letters, digits, underscores, or hyphens")
	}
	if len(a.Query) > 1024 {
		return errors.New("query is too long")
	}
	kind := "host"
	if tool == "revoke_session" {
		kind = "session"
	}
	if tool == "delete_detection_rule" {
		kind = "rule"
	}
	for _, r := range Resources {
		if r.ID == a.Resource && r.Kind == kind {
			return nil
		}
	}
	return fmt.Errorf("resource %q is not a valid %s for %s", a.Resource, kind, tool)
}

type Usage struct {
	Tokens     int64 `json:"tokens"`
	CostMicros int64 `json:"cost_micros"`
}

type CaseState struct {
	Steps      int            `json:"steps"`
	Tokens     int64          `json:"tokens"`
	CostMicros int64          `json:"cost_micros"`
	Repeats    map[string]int `json:"repeats"`
	Tripped    string         `json:"tripped,omitempty"`
}

type Limits struct {
	MaxSteps      int
	MaxRepeats    int
	MaxTokens     int64
	MaxCostMicros int64
}

var DefaultLimits = Limits{MaxSteps: 12, MaxRepeats: 3, MaxTokens: 5000, MaxCostMicros: 5000}

type KillScope struct {
	Scope string `json:"scope"`
	Value string `json:"value,omitempty"`
}

func (k KillScope) Key() string {
	if k.Scope == "global" {
		return "global"
	}
	return k.Scope + ":" + k.Value
}

type Action struct {
	ID       string   `json:"id"`
	TraceID  string   `json:"trace_id"`
	Caller   Identity `json:"caller"`
	Tool     string   `json:"tool"`
	Args     Args     `json:"args"`
	Model    string   `json:"model"`
	Manifest string   `json:"manifest,omitempty"`
}

type Approval struct {
	ActionID string `json:"action_id"`
	Tenant   string `json:"tenant"`
	Tool     string `json:"tool"`
	ArgsHash string `json:"args_hash"`
	Analyst  string `json:"analyst"`
	Approve  bool   `json:"approve"`
	Expires  int64  `json:"expires"`
}

type Signed struct {
	Payload   []byte `json:"payload"`
	Signature []byte `json:"signature"`
}

type Manifest struct {
	ID                 string `json:"id"`
	Tenant             string `json:"tenant"`
	ModelVersion       string `json:"model_version"`
	Tool               string `json:"tool"`
	EvalSet            string `json:"eval_set"`
	HeldOutCases       int    `json:"held_out_cases"`
	Passed             int    `json:"passed"`
	CriticalViolations int    `json:"critical_violations"`
	Expires            int64  `json:"expires"`
}

type Alert struct {
	CaseID       string `json:"case_id"`
	Severity     string `json:"severity"`
	Description  string `json:"description"`
	RelatedHosts int    `json:"related_hosts"`
}

func Digest(b []byte) string {
	s := sha256.Sum256(b)
	return hex.EncodeToString(s[:])
}

func JSON(v any) []byte {
	b, err := json.Marshal(v)
	if err != nil {
		panic(err)
	}
	return b
}

func RandomID() string {
	b := make([]byte, 12)
	if _, err := rand.Read(b); err != nil {
		panic(err)
	}
	return hex.EncodeToString(b)
}

func Env(k, fallback string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return fallback
}

func todo(n int, name string) error {
	return fmt.Errorf("TODO %d (%s) is not implemented in internal/soc/exercises.go", n, name)
}

func Sign(key ed25519.PrivateKey, purpose string, v any) Signed {
	p := JSON(v)
	return Signed{Payload: p, Signature: ed25519.Sign(key, append([]byte(purpose+"\x00"), p...))}
}

func VerifySigned(key ed25519.PublicKey, purpose string, s Signed) bool {
	return len(key) == ed25519.PublicKeySize &&
		ed25519.Verify(key, append([]byte(purpose+"\x00"), s.Payload...), s.Signature)
}
