package soc

import (
	"errors"
	"fmt"
	"strings"
)

func parseIdentity(id, role string) (Identity, error) {
	const prefix = "spiffe://soc.local/tenant/"
	if !strings.HasPrefix(id, prefix) {
		return Identity{}, errors.New("identity is not in the SOC trust domain")
	}
	p := strings.Split(strings.TrimPrefix(id, prefix), "/")
	if len(p) != 3 || p[1] != role || !safeID.MatchString(p[0]) || !safeID.MatchString(p[2]) {
		return Identity{}, fmt.Errorf("identity is not a valid %s: %s", role, id)
	}
	return Identity{SPIFFEID: id, Tenant: p[0], Role: role, Name: p[2]}, nil
}
