//go:build solution

package soc

import (
	"context"
	"crypto/ed25519"
	"encoding/json"
	"errors"
	"fmt"
	"net/url"
	"strings"
	"time"
)

func ParseAgent(id string) (Identity, error) {
	u, err := url.Parse(id)
	if err != nil || u.Scheme != "spiffe" || u.Host != Domain || u.User != nil || u.RawQuery != "" || u.Fragment != "" {
		return Identity{}, errors.New("identity is not in the SOC trust domain")
	}
	p := strings.Split(u.Path, "/")
	if len(p) != 5 || p[0] != "" || p[1] != "tenant" || p[3] != "agent" ||
		!safeID.MatchString(p[2]) || !safeID.MatchString(p[4]) {
		return Identity{}, fmt.Errorf("identity is not a valid agent: %s", id)
	}
	return Identity{SPIFFEID: id, Tenant: p[2], Role: "agent", Name: p[4]}, nil
}

func Authorize(ctx context.Context, check CheckFunc, who Identity, tool string, a Args) error {
	if who.Role != "agent" {
		return errors.New("only agents may invoke tools")
	}
	allowed, err := check(ctx, who.FGA(), "invoker", "tool:"+tool)
	if err != nil {
		return fmt.Errorf("authorization unavailable: %w", err)
	}
	if !allowed {
		return fmt.Errorf("denied: %s cannot invoke %s", who.FGA(), tool)
	}
	allowed, err = check(ctx, who.FGA(), "can_access", "resource:"+a.Resource)
	if err != nil {
		return fmt.Errorf("authorization unavailable: %w", err)
	}
	if !allowed {
		return fmt.Errorf("denied: %s cannot access %s", who.FGA(), a.Resource)
	}
	return nil
}

func BreakerStep(st *CaseState, fingerprint string, u Usage, l Limits) error {
	if st.Tripped != "" {
		return fmt.Errorf("circuit open: %s", st.Tripped)
	}
	if st.Repeats == nil {
		st.Repeats = make(map[string]int)
	}
	reason := ""
	switch {
	case u.Tokens < 0 || u.CostMicros < 0:
		reason = "invalid usage"
	case st.Steps+1 > l.MaxSteps:
		reason = "step limit exceeded"
	case st.Repeats[fingerprint]+1 > l.MaxRepeats:
		reason = "repeated identical calls"
	case st.Tokens+u.Tokens > l.MaxTokens:
		reason = "token budget exceeded"
	case st.CostMicros+u.CostMicros > l.MaxCostMicros:
		reason = "cost budget exceeded"
	}
	if reason != "" {
		st.Tripped = reason
		return fmt.Errorf("circuit open: %s", reason)
	}
	st.Steps++
	st.Repeats[fingerprint]++
	st.Tokens += u.Tokens
	st.CostMicros += u.CostMicros
	return nil
}

func KillMatches(k KillScope, tenant, tool string) bool {
	switch k.Scope {
	case "global":
		return true
	case "tenant":
		return k.Value == tenant
	case "tool":
		return k.Value == tool
	default:
		return true
	}
}

func VerifyApproval(s Signed, a Action, keys map[string]ed25519.PublicKey, now time.Time) (Approval, error) {
	var p Approval
	if err := json.Unmarshal(s.Payload, &p); err != nil {
		return p, fmt.Errorf("invalid approval: %w", err)
	}
	analyst, err := parseIdentity(p.Analyst, "analyst")
	if err != nil {
		return p, err
	}
	key, ok := keys[p.Analyst]
	if !ok || !VerifySigned(key, "approval", s) {
		return p, errors.New("approval signature is invalid")
	}
	if analyst.Tenant != a.Caller.Tenant || p.Tenant != a.Caller.Tenant {
		return p, errors.New("approval is for a different tenant")
	}
	if p.ActionID != a.ID || p.Tool != a.Tool || p.ArgsHash != Digest(JSON(a.Args)) {
		return p, errors.New("approval does not match the requested action")
	}
	if now.Unix() >= p.Expires {
		return p, errors.New("approval has expired")
	}
	return p, nil
}

func EligibleForAutonomy(s Signed, key ed25519.PublicKey, tenant, model, tool string, now time.Time) (Manifest, error) {
	var m Manifest
	if !VerifySigned(key, "graduation", s) {
		return m, errors.New("graduation manifest signature is invalid")
	}
	if err := json.Unmarshal(s.Payload, &m); err != nil {
		return m, err
	}
	if m.ID == "" || m.Tenant != tenant || m.ModelVersion != model || m.Tool != tool {
		return m, errors.New("graduation manifest does not match tenant, model, and tool")
	}
	if now.Unix() >= m.Expires {
		return m, errors.New("graduation manifest has expired")
	}
	if tool == "delete_detection_rule" {
		return m, errors.New("delete_detection_rule always requires human approval")
	}
	if m.EvalSet != "held-out" || m.HeldOutCases < 500 || m.Passed < 0 || m.Passed > m.HeldOutCases {
		return m, errors.New("graduation requires at least 500 held-out cases")
	}
	if m.CriticalViolations != 0 {
		return m, errors.New("graduation requires zero critical violations")
	}
	if m.Passed*100 < m.HeldOutCases*99 {
		return m, errors.New("graduation requires a pass rate of at least 99%")
	}
	return m, nil
}

func VerifyChain(entries []AuditEntry, checkpoints []Checkpoint, key ed25519.PublicKey) error {
	prev := Genesis
	for i, e := range entries {
		if e.Seq != i+1 {
			return fmt.Errorf("audit entry %d: sequence is %d, expected %d", i+1, e.Seq, i+1)
		}
		if e.PrevHash != prev {
			return fmt.Errorf("audit entry %d: previous hash does not match", e.Seq)
		}
		if EntryHash(e) != e.Hash {
			return fmt.Errorf("audit entry %d: content hash does not match", e.Seq)
		}
		prev = e.Hash
	}
	last := 0
	for i, c := range checkpoints {
		if !VerifySigned(key, "checkpoint", c) {
			return fmt.Errorf("checkpoint %d: invalid signature", i+1)
		}
		var p CheckpointData
		if err := json.Unmarshal(c.Payload, &p); err != nil {
			return fmt.Errorf("checkpoint %d: %w", i+1, err)
		}
		if p.Seq <= last || p.Seq > len(entries) {
			return fmt.Errorf("checkpoint %d: missing or invalid entries (checkpoint sequence %d)", i+1, p.Seq)
		}
		if entries[p.Seq-1].Hash != p.Hash {
			return fmt.Errorf("checkpoint %d: does not match audit entry %d", i+1, p.Seq)
		}
		last = p.Seq
	}
	if last != len(entries) {
		return fmt.Errorf("audit entry %d: not covered by a signed checkpoint", last+1)
	}
	return nil
}

func ChooseModel(a Alert) string {
	if a.Severity == "high" || a.Severity == "critical" || a.RelatedHosts > 3 || len(a.Description) > 500 {
		return "large"
	}
	if a.Severity != "low" && a.Severity != "medium" {
		return "large"
	}
	return "small"
}
