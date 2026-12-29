//go:build !solution

// This is the file you edit. Each function fails closed until you implement it.
package soc

import (
	"context"
	"crypto/ed25519"
	"time"
)

var (
	_ context.Context
	_ ed25519.PublicKey
	_ time.Time
)

// TODO 1: Accept spiffe://soc.local/tenant/<tenant>/agent/<name>. See parseIdentity in identity.go, but write your own parser here if you prefer.
func ParseAgent(id string) (Identity, error) {
	return Identity{}, todo(1, "ParseAgent")
}

// TODO 2: Call check for (who.FGA(), "invoker", "tool:"+tool) and (who.FGA(), "can_access", "resource:"+a.Resource). Deny if either check fails.
func Authorize(ctx context.Context, check CheckFunc, who Identity, tool string, a Args) error {
	return todo(2, "Authorize")
}

// TODO 3: If st.Tripped is set, reject immediately. Check steps, repeated fingerprints, tokens, and cost. On a violation, set st.Tripped; otherwise record the usage.
func BreakerStep(st *CaseState, fingerprint string, u Usage, l Limits) error {
	return todo(3, "BreakerStep")
}

// TODO 4: Match global, tenant, or tool scope against the supplied tenant and tool. Treat an unknown scope as killed.
func KillMatches(k KillScope, tenant, tool string) bool {
	return true // TODO 4: KillMatches
}

// TODO 5: Decode Signed.Payload into Approval, look up the analyst's key, verify the signature with VerifySigned(key, "approval", s), then bind it to a and check expiry.
func VerifyApproval(s Signed, a Action, keys map[string]ed25519.PublicKey, now time.Time) (Approval, error) {
	return Approval{}, todo(5, "VerifyApproval")
}

// TODO 6: Verify s with purpose "graduation". Require held-out evidence: >=500 cases, >=99% passed, zero critical violations, matching scope, and no expiry.
func EligibleForAutonomy(s Signed, key ed25519.PublicKey, tenant, model, tool string, now time.Time) (Manifest, error) {
	return Manifest{}, todo(6, "EligibleForAutonomy")
}

// TODO 7: Walk entries from Genesis. Check Seq, PrevHash, and EntryHash. Then verify every checkpoint signature and make sure checkpoints cover the final entry.
func VerifyChain(entries []AuditEntry, checkpoints []Checkpoint, key ed25519.PublicKey) error {
	return todo(7, "VerifyChain")
}

// TODO 8: Return "small" for low/medium severity with few hosts and a short description; otherwise return "large".
func ChooseModel(a Alert) string {
	return "" // TODO 8: ChooseModel
}
