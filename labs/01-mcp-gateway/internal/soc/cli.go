package soc

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
)

type Conn struct {
	client *http.Client
	url    string
	self   string
}

func connect(ctx context.Context, replica string) (*Conn, func(), error) {
	src, err := Source(ctx)
	if err != nil {
		return nil, nil, err
	}
	svid, err := src.GetX509SVID()
	if err != nil {
		src.Close()
		return nil, nil, err
	}
	url := Env("GATEWAY_URL", "https://127.0.0.1:8443")
	if replica == "2" {
		url = Env("GATEWAY2_URL", "https://127.0.0.1:8445")
	}
	return &Conn{client: TLSClient(src, GatewayID), url: url, self: svid.ID.String()}, func() { src.Close() }, nil
}

func post(ctx context.Context, c *Conn, path string, in any, headers map[string]string) (map[string]any, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.url+path, bytes.NewReader(JSON(in)))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	resp, err := c.client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	b, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, err
	}
	var out map[string]any
	if err := json.Unmarshal(b, &out); err != nil {
		return nil, fmt.Errorf("%s: %s", resp.Status, strings.TrimSpace(string(b)))
	}
	if resp.StatusCode >= 300 {
		return out, fmt.Errorf("%v", out["error"])
	}
	return out, nil
}

func Print(v any) {
	e := json.NewEncoder(os.Stdout)
	e.SetIndent("", "  ")
	e.Encode(v)
}

func CLI(ctx context.Context, cmd string, args []string) error {
	fs := flag.NewFlagSet(cmd, flag.ContinueOnError)
	tool := fs.String("tool", "", "tool name")
	resource := fs.String("resource", "ws-tenant-a", "resource identifier")
	caseID := fs.String("case", "", "case identifier")
	query := fs.String("query", "", "query text")
	header := fs.String("header-tenant", "", "send untrusted identity headers to demonstrate that they are ignored")
	open := fs.Bool("open", false, "call the unprotected synthetic baseline")
	replica := fs.String("replica", "1", "gateway replica, 1 or 2")
	scope := fs.String("scope", "global", "kill scope: global, tenant, or tool")
	value := fs.String("value", "", "tenant or tool for a scoped kill")
	id := fs.String("id", "", "action identifier")
	reject := fs.Bool("reject", false, "reject the approval")
	alter := fs.Bool("alter", false, "test an approval bound to different arguments")
	expired := fs.Bool("expired", false, "test an expired approval")
	weak := fs.Bool("weak", false, "test a graduation manifest with insufficient evidence")
	severity := fs.String("severity", "low", "alert severity")
	hosts := fs.Int("hosts", 1, "number of related hosts")
	file := fs.String("file", "", "audit file")
	if err := fs.Parse(args); err != nil {
		return err
	}
	if *caseID == "" {
		*caseID = "case-" + RandomID()[:8]
	}

	switch cmd {
	case "keys":
		if err := os.MkdirAll(KeyDir(), 0700); err != nil {
			return err
		}
		for _, n := range []string{"audit", "analyst-a", "analyst-b", "release"} {
			if err := WriteKeyPair(KeyDir(), n); err != nil {
				return err
			}
		}
		fmt.Println("keys ready in", KeyDir())
		return nil
	case "fga-init":
		var err error
		for i := 0; i < 30; i++ {
			err = BootstrapFGA(ctx, Env("OPENFGA_URL", "http://127.0.0.1:8080"))
			if err == nil {
				fmt.Println("OpenFGA store soc-lab ready")
				return nil
			}
			time.Sleep(time.Second)
		}
		return err
	case "verify-audit":
		pub, err := LoadPublic(KeyDir(), "audit")
		if err != nil {
			return err
		}
		files := []string{*file}
		if *file == "" {
			files, err = filepath.Glob(filepath.Join(DataDir(), "*.jsonl"))
			if err != nil {
				return err
			}
			sort.Strings(files)
		}
		if len(files) == 0 {
			return errors.New("no audit files found")
		}
		var failed []string
		results := []M{}
		for _, f := range files {
			n, err := VerifyAuditFile(f, pub)
			if err != nil {
				failed = append(failed, f+": "+err.Error())
			} else {
				results = append(results, M{"file": f, "status": "verified", "entries": n})
			}
		}
		if len(failed) > 0 {
			return errors.New(strings.Join(failed, "; "))
		}
		Print(M{"status": "verified", "files": results})
		return nil
	case "audit-integrity":
		return auditIntegrity()
	}

	if *tool == "" {
		if cmd == "graduate" {
			*tool = "isolate_host"
		} else {
			*tool = "query_siem"
		}
	}
	a := Args{Resource: *resource, CaseID: *caseID, Query: *query}
	headers := map[string]string{}
	if *header != "" {
		headers["X-Tenant-ID"] = *header
		headers["X-SOC-Tenant"] = *header
		headers["X-Spiffe-ID"] = "spiffe://soc.local/tenant/" + *header + "/agent/triage"
	}
	if cmd == "call" && *open {
		out, err := CallMCP(ctx, &http.Client{Timeout: 30 * time.Second}, Env("OPEN_MOCK_URL", "http://127.0.0.1:8088/mcp"), *tool, a, headers)
		if err != nil {
			return err
		}
		Print(out)
		return nil
	}

	c, closeFn, err := connect(ctx, *replica)
	if err != nil {
		return err
	}
	defer closeFn()
	var out map[string]any
	switch cmd {
	case "whoami":
		out, err = post(ctx, c, "/whoami", M{}, headers)
	case "tools":
		var names []string
		names, err = ListMCP(ctx, c.client, c.url+"/mcp")
		sort.Strings(names)
		out = M{"tools": names}
	case "call":
		out, err = CallMCP(ctx, c.client, c.url+"/mcp", *tool, a, headers)
	case "kill", "unkill":
		out, err = post(ctx, c, "/admin/kill", M{"scope": *scope, "value": *value, "clear": cmd == "unkill"}, nil)
	case "state":
		out, err = post(ctx, c, "/admin/state", M{}, nil)
	case "action":
		out, err = post(ctx, c, "/action", M{"action_id": *id}, nil)
	case "approve":
		var pending map[string]any
		pending, err = post(ctx, c, "/action", M{"action_id": *id}, nil)
		if err != nil {
			break
		}
		var action Action
		if err = json.Unmarshal(JSON(pending["action"]), &action); err != nil {
			break
		}
		analyst, e := parseIdentity(c.self, "analyst")
		if e != nil {
			err = e
			break
		}
		name := ""
		switch c.self {
		case AnalystA:
			name = "analyst-a"
		case AnalystB:
			name = "analyst-b"
		default:
			err = errors.New("unknown analyst")
		}
		if err != nil {
			break
		}
		key, e := LoadPrivate(KeyDir(), name)
		if e != nil {
			err = e
			break
		}
		argsHash := Digest(JSON(action.Args))
		if *alter {
			changed := action.Args
			changed.Query = "different request"
			argsHash = Digest(JSON(changed))
		}
		expires := time.Now().Add(2 * time.Minute)
		if *expired {
			expires = time.Now().Add(-time.Minute)
		}
		signed := Sign(key, "approval", Approval{
			ActionID: action.ID, Tenant: analyst.Tenant, Tool: action.Tool,
			ArgsHash: argsHash, Analyst: c.self, Approve: !*reject, Expires: expires.Unix(),
		})
		out, err = post(ctx, c, "/approve", signed, nil)
		if err != nil {
			break
		}
		for i := 0; i < 50; i++ {
			final, e := post(ctx, c, "/action", M{"action_id": *id}, nil)
			if e != nil {
				err = e
				break
			}
			if result, ok := final["result"]; ok {
				out = M{"action_id": *id, "result": result, "trace_id": action.TraceID}
				break
			}
			time.Sleep(100 * time.Millisecond)
		}
	case "graduate":
		key, e := LoadPrivate(KeyDir(), "release")
		if e != nil {
			err = e
			break
		}
		m := Manifest{
			ID: "eval-" + RandomID(), Tenant: "tenant-a", ModelVersion: ModelVersion("large"),
			Tool: *tool, EvalSet: "held-out", HeldOutCases: 500, Passed: 496,
			Expires: time.Now().Add(time.Hour).Unix(),
		}
		if *weak {
			m.Passed = 450
		}
		out, err = post(ctx, c, "/admin/graduate", Sign(key, "graduation", m), nil)
	case "route":
		out, err = post(ctx, c, "/route", Alert{CaseID: *caseID, Severity: *severity, Description: "synthetic alert", RelatedHosts: *hosts}, nil)
	case "metrics":
		req, e := http.NewRequestWithContext(ctx, http.MethodGet, c.url+"/metrics", nil)
		if e != nil {
			return e
		}
		resp, e := c.client.Do(req)
		if e != nil {
			return e
		}
		defer resp.Body.Close()
		_, err = io.Copy(os.Stdout, resp.Body)
		return err
	default:
		return fmt.Errorf("unknown command %q", cmd)
	}
	if err != nil {
		return err
	}
	Print(out)
	return nil
}

func auditIntegrity() error {
	files, err := filepath.Glob(filepath.Join(DataDir(), "*.jsonl"))
	if err != nil {
		return err
	}
	sort.Strings(files)
	pub, err := LoadPublic(KeyDir(), "audit")
	if err != nil {
		return err
	}
	for _, f := range files {
		n, err := VerifyAuditFile(f, pub)
		if err != nil {
			return fmt.Errorf("original audit log %s: %w", f, err)
		}
		if n == 0 {
			continue
		}
		target := (n + 1) / 2
		copied, err := WritePrivateCopy(f, func(lines []string) []string {
			var e AuditEntry
			json.Unmarshal([]byte(lines[target-1]), &e)
			e.Decision = "modified"
			lines[target-1] = string(JSON(e))
			return lines
		})
		if err != nil {
			return err
		}
		defer os.RemoveAll(filepath.Dir(copied))
		_, verifyErr := VerifyAuditFile(copied, pub)
		if verifyErr == nil {
			return errors.New("modified audit entry was not detected")
		}
		if strings.Contains(verifyErr.Error(), "TODO") {
			return verifyErr
		}
		Print(M{"status": "tamper_detected", "original": f, "original_status": "verified",
			"modified_entry": target, "verification_error": verifyErr.Error()})
		return nil
	}
	return errors.New("no audit entries found")
}
