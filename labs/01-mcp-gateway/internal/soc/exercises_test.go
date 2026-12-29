package soc

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"errors"
	"net/http"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func keys(t *testing.T) (ed25519.PublicKey, ed25519.PrivateKey) {
	t.Helper()
	pub, priv, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	return pub, priv
}

var agentA = Identity{SPIFFEID: "spiffe://soc.local/tenant/tenant-a/agent/triage", Tenant: "tenant-a", Role: "agent", Name: "triage"}

func TestTODO1ParseAgent(t *testing.T) {
	got, err := ParseAgent(agentA.SPIFFEID)
	if err != nil || got != agentA {
		t.Fatalf("TODO 1: valid agent identity: got %+v, err %v", got, err)
	}
	for _, bad := range []string{
		"spiffe://other.local/tenant/tenant-a/agent/triage",
		AnalystA, OperatorID,
		"spiffe://soc.local/tenant/tenant-a/agent/triage/extra",
		"spiffe://soc.local/tenant//agent/triage",
		"spiffe://soc.local/tenant/tenant-a/agent/triage?tenant=tenant-b",
	} {
		if _, err := ParseAgent(bad); err == nil {
			t.Errorf("TODO 1: accepted invalid identity %q", bad)
		}
	}
}

func TestTODO2Authorize(t *testing.T) {
	check := func(ctx context.Context, user, relation, object string) (bool, error) {
		if user != "agent:tenant-a-triage" {
			return false, nil
		}
		return (relation == "invoker" && object == "tool:isolate_host") ||
			(relation == "can_access" && object == "resource:ws-tenant-a"), nil
	}
	ctx := context.Background()
	if err := Authorize(ctx, check, agentA, "isolate_host", Args{Resource: "ws-tenant-a"}); err != nil {
		t.Fatalf("TODO 2: permitted call denied: %v", err)
	}
	if err := Authorize(ctx, check, agentA, "isolate_host", Args{Resource: "prod-db-tenant-b"}); err == nil {
		t.Error("TODO 2: cross-tenant resource allowed")
	}
	if err := Authorize(ctx, check, agentA, "delete_detection_rule", Args{Resource: "ws-tenant-a"}); err == nil {
		t.Error("TODO 2: ungranted tool allowed")
	}
	down := func(context.Context, string, string, string) (bool, error) { return false, errors.New("offline") }
	if err := Authorize(ctx, down, agentA, "isolate_host", Args{Resource: "ws-tenant-a"}); err == nil {
		t.Error("TODO 2: allowed a call while OpenFGA was unavailable")
	}
}

func TestTODO3Breaker(t *testing.T) {
	u := Usage{Tokens: 10, CostMicros: 10}
	cases := []struct {
		name   string
		limits Limits
		prints []string
		usage  []Usage
	}{
		{"steps", Limits{MaxSteps: 2, MaxRepeats: 9, MaxTokens: 1000, MaxCostMicros: 1000}, []string{"a", "b", "c"}, nil},
		{"repeats", Limits{MaxSteps: 9, MaxRepeats: 2, MaxTokens: 1000, MaxCostMicros: 1000}, []string{"a", "a", "a"}, nil},
		{"tokens", Limits{MaxSteps: 9, MaxRepeats: 9, MaxTokens: 25, MaxCostMicros: 1000}, []string{"a", "b", "c"}, nil},
		{"cost", Limits{MaxSteps: 9, MaxRepeats: 9, MaxTokens: 1000, MaxCostMicros: 25}, []string{"a", "b", "c"}, nil},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			var st CaseState
			for i, fp := range tc.prints {
				err := BreakerStep(&st, fp, u, tc.limits)
				if i < 2 && err != nil {
					t.Fatalf("TODO 3: call %d should be allowed: %v", i+1, err)
				}
				if i == 2 && (err == nil || st.Tripped == "") {
					t.Fatalf("TODO 3: %s limit did not open the circuit", tc.name)
				}
			}
			if err := BreakerStep(&st, "fresh", Usage{}, tc.limits); err == nil {
				t.Error("TODO 3: open circuit allowed another call")
			}
		})
	}
	var st CaseState
	if err := BreakerStep(&st, "x", Usage{Tokens: -1}, DefaultLimits); err == nil {
		t.Error("TODO 3: negative usage accepted")
	}
}

func TestTODO4KillMatches(t *testing.T) {
	for _, tc := range []struct {
		k    KillScope
		want bool
	}{
		{KillScope{Scope: "global"}, true},
		{KillScope{Scope: "tenant", Value: "tenant-a"}, true},
		{KillScope{Scope: "tenant", Value: "tenant-b"}, false},
		{KillScope{Scope: "tool", Value: "query_siem"}, true},
		{KillScope{Scope: "tool", Value: "isolate_host"}, false},
		{KillScope{Scope: "unknown"}, true},
	} {
		if got := KillMatches(tc.k, "tenant-a", "query_siem"); got != tc.want {
			t.Errorf("TODO 4 (KillMatches in internal/soc/exercises.go): %+v got %v, want %v", tc.k, got, tc.want)
		}
	}
}

func TestTODO5VerifyApproval(t *testing.T) {
	pub, priv := keys(t)
	a := Action{ID: "action1", Caller: agentA, Tool: "isolate_host", Args: Args{Resource: "dc-tenant-a", CaseID: "case1"}}
	now := time.Unix(1800000000, 0)
	base := Approval{ActionID: a.ID, Tenant: "tenant-a", Tool: a.Tool, ArgsHash: Digest(JSON(a.Args)), Analyst: AnalystA, Approve: true, Expires: now.Add(time.Minute).Unix()}
	_, other := keys(t)
	trusted := map[string]ed25519.PublicKey{AnalystA: pub, AnalystB: pub}
	if _, err := VerifyApproval(Sign(priv, "approval", base), a, trusted, now); err != nil {
		t.Fatalf("TODO 5: valid approval rejected: %v", err)
	}
	mutate := func(f func(*Approval)) Signed {
		p := base
		f(&p)
		return Sign(priv, "approval", p)
	}
	tests := map[string]Signed{
		"wrong key":      Sign(other, "approval", base),
		"wrong purpose":  Sign(priv, "graduation", base),
		"other action":   mutate(func(p *Approval) { p.ActionID = "action2" }),
		"other tool":     mutate(func(p *Approval) { p.Tool = "revoke_session" }),
		"other args":     mutate(func(p *Approval) { p.ArgsHash = "changed" }),
		"expired":        mutate(func(p *Approval) { p.Expires = now.Unix() }),
		"other analyst":  mutate(func(p *Approval) { p.Analyst = AnalystB }),
		"unknown signer": mutate(func(p *Approval) { p.Analyst = agentA.SPIFFEID }),
	}
	for name, s := range tests {
		if _, err := VerifyApproval(s, a, trusted, now); err == nil {
			t.Errorf("TODO 5: accepted %s approval", name)
		}
	}
}

func TestTODO6Graduation(t *testing.T) {
	pub, priv := keys(t)
	_, other := keys(t)
	now := time.Unix(1800000000, 0)
	base := Manifest{ID: "m1", Tenant: "tenant-a", ModelVersion: "v1", Tool: "isolate_host", EvalSet: "held-out", HeldOutCases: 500, Passed: 495, Expires: now.Add(time.Hour).Unix()}
	check := func(s Signed, tool string) error {
		_, err := EligibleForAutonomy(s, pub, "tenant-a", "v1", tool, now)
		return err
	}
	if err := check(Sign(priv, "graduation", base), "isolate_host"); err != nil {
		t.Fatalf("TODO 6: valid manifest rejected: %v", err)
	}
	mutate := func(f func(*Manifest)) Signed {
		m := base
		f(&m)
		return Sign(priv, "graduation", m)
	}
	tests := map[string]Signed{
		"wrong signature": Sign(other, "graduation", base),
		"few cases":       mutate(func(m *Manifest) { m.HeldOutCases = 499; m.Passed = 499 }),
		"low pass rate":   mutate(func(m *Manifest) { m.Passed = 494 }),
		"critical":        mutate(func(m *Manifest) { m.CriticalViolations = 1 }),
		"training set":    mutate(func(m *Manifest) { m.EvalSet = "train" }),
		"other model":     mutate(func(m *Manifest) { m.ModelVersion = "v2" }),
		"other tenant":    mutate(func(m *Manifest) { m.Tenant = "tenant-b" }),
		"expired":         mutate(func(m *Manifest) { m.Expires = now.Unix() }),
		"impossible":      mutate(func(m *Manifest) { m.Passed = 501 }),
	}
	for name, s := range tests {
		if err := check(s, "isolate_host"); err == nil {
			t.Errorf("TODO 6: accepted %s manifest", name)
		}
	}
	del := mutate(func(m *Manifest) { m.Tool = "delete_detection_rule" })
	if err := check(del, "delete_detection_rule"); err == nil {
		t.Error("TODO 6: destructive deletion must always require approval")
	}
}

func TestTODO7VerifyChain(t *testing.T) {
	pub, priv := keys(t)
	path := filepath.Join(t.TempDir(), "audit.jsonl")
	a, err := OpenAudit(path, priv)
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 3; i++ {
		if err := a.Add(AuditEntry{Decision: "authorized", Tool: "query_siem"}); err != nil {
			t.Fatal(err)
		}
	}
	entries, _ := ReadLines[AuditEntry](path)
	cps, _ := ReadLines[Checkpoint](CheckpointPath(path))
	if err := VerifyChain(entries, cps, pub); err != nil {
		t.Fatalf("TODO 7: valid chain rejected: %v", err)
	}
	clone := func() []AuditEntry { return append([]AuditEntry(nil), entries...) }

	edited := clone()
	edited[1].Decision = "modified"
	if err := VerifyChain(edited, cps, pub); err == nil || !strings.Contains(err.Error(), "2") {
		t.Errorf("TODO 7: edited entry 2 should be reported, got %v", err)
	}
	deleted := []AuditEntry{entries[0], entries[2]}
	if VerifyChain(deleted, cps, pub) == nil {
		t.Error("TODO 7: deleted entry not detected")
	}
	reordered := []AuditEntry{entries[0], entries[2], entries[1]}
	if VerifyChain(reordered, cps, pub) == nil {
		t.Error("TODO 7: reordered entries not detected")
	}
	if VerifyChain(entries[:2], cps, pub) == nil {
		t.Error("TODO 7: truncated log not detected")
	}
	if VerifyChain(entries, nil, pub) == nil {
		t.Error("TODO 7: missing checkpoints not detected")
	}
	rewritten := clone()
	rewritten[1].Decision = "modified"
	for i := 1; i < len(rewritten); i++ {
		rewritten[i].PrevHash = rewritten[i-1].Hash
		rewritten[i].Hash = EntryHash(rewritten[i])
	}
	if VerifyChain(rewritten, cps, pub) == nil {
		t.Error("TODO 7: recomputed chain must disagree with signed checkpoints")
	}
	bad := append([]Checkpoint(nil), cps...)
	_, other := keys(t)
	bad[0] = Sign(other, "checkpoint", CheckpointData{Seq: 1, Hash: entries[0].Hash})
	if VerifyChain(entries, bad, pub) == nil {
		t.Error("TODO 7: forged checkpoint accepted")
	}
}

func TestTODO8ChooseModel(t *testing.T) {
	for _, tc := range []struct {
		a    Alert
		want string
	}{
		{Alert{Severity: "low"}, "small"},
		{Alert{Severity: "medium", RelatedHosts: 2}, "small"},
		{Alert{Severity: "high"}, "large"},
		{Alert{Severity: "critical"}, "large"},
		{Alert{Severity: "low", RelatedHosts: 4}, "large"},
		{Alert{Severity: "low", Description: strings.Repeat("x", 501)}, "large"},
		{Alert{Severity: "unknown"}, "large"},
	} {
		if got := ChooseModel(tc.a); got != tc.want {
			t.Errorf("TODO 8 (ChooseModel in internal/soc/exercises.go): got %q, want %q for severity %s", got, tc.want, tc.a.Severity)
		}
	}
}

func TestPlumbingStripIdentity(t *testing.T) {
	h := http.Header{}
	h.Set("X-Tenant-ID", "tenant-b")
	h.Set("X-SOC-Tenant", "tenant-b")
	h.Set("X-Spiffe-ID", "claimed")
	h.Set("Forwarded", "for=192.0.2.1")
	h.Set("Content-Type", "application/json")
	StripIdentity(h)
	if len(h) != 1 || h.Get("Content-Type") != "application/json" {
		t.Fatalf("unexpected remaining headers: %v", h)
	}
}
