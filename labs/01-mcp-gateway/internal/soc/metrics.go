package soc

import (
	"crypto/ed25519"
	"fmt"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

var auditVerifyOK atomic.Int64
var auditVerifyFail atomic.Int64

func VerifyMetrics(ok bool) {
	if ok {
		auditVerifyOK.Add(1)
	} else {
		auditVerifyFail.Add(1)
	}
}

type metricSet struct {
	mu           sync.Mutex
	decisions    map[string]int
	latencies    []float64
	propagations []float64
}

var Metrics = &metricSet{decisions: map[string]int{}}

func (m *metricSet) decision(d string) {
	m.mu.Lock()
	m.decisions[d]++
	m.mu.Unlock()
}

func (m *metricSet) latency(d time.Duration) {
	m.mu.Lock()
	m.latencies = appendBounded(m.latencies, d.Seconds())
	m.mu.Unlock()
}

func (m *metricSet) propagation(d time.Duration) {
	m.mu.Lock()
	m.propagations = appendBounded(m.propagations, d.Seconds())
	m.mu.Unlock()
}

func appendBounded(xs []float64, v float64) []float64 {
	if len(xs) >= 1000 {
		xs = xs[1:]
	}
	return append(xs, v)
}

func percentile(xs []float64, p float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	c := append([]float64(nil), xs...)
	sort.Float64s(c)
	i := int(float64(len(c)-1)*p + 0.5)
	return c[i]
}

func (m *metricSet) render(g *Gateway) []byte {
	m.mu.Lock()
	var b strings.Builder
	var keys []string
	for k := range m.decisions {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	b.WriteString("# TYPE soc_audit_decisions_total counter\n")
	for _, k := range keys {
		fmt.Fprintf(&b, "soc_audit_decisions_total{decision=%q} %d\n", k, m.decisions[k])
	}
	fmt.Fprintf(&b, "# TYPE soc_decision_latency_p99_seconds gauge\nsoc_decision_latency_p99_seconds %g\n", percentile(m.latencies, .99))
	fmt.Fprintf(&b, "# TYPE soc_kill_propagation_p99_seconds gauge\nsoc_kill_propagation_p99_seconds %g\n", percentile(m.propagations, .99))
	m.mu.Unlock()
	_, err := g.audit.Verify(auditPublic(g))
	valid := 1
	if err != nil {
		valid = 0
	}
	fmt.Fprintf(&b, "# TYPE soc_audit_verify_success gauge\nsoc_audit_verify_success %d\n", valid)
	return []byte(b.String())
}

func auditPublic(g *Gateway) ed25519.PublicKey {
	return g.audit.key.Public().(ed25519.PublicKey)
}
