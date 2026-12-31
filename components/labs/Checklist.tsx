import React, { useEffect, useState } from 'react'

type Item = { id: string; label: string }

const all: Record<string, Item[]> = {
  "lab0": [
    {
      "id": "1",
      "label": "Install and verify the NVIDIA Container Toolkit"
    },
    {
      "id": "2",
      "label": "Create the kind cluster and run the GPU smoke test"
    },
    {
      "id": "3",
      "label": "Scrape DCGM metrics and open the Grafana dashboard"
    },
    {
      "id": "4",
      "label": "Run the failure exercise and save a baseline"
    }
  ],
  "lab1": [
    {
      "id": "1",
      "label": "Start Compose and compare the unprotected baseline"
    },
    {
      "id": "2",
      "label": "TODO 1: derive identity from the SVID"
    },
    {
      "id": "3",
      "label": "TODO 2: implement tool and resource authorization"
    },
    {
      "id": "4",
      "label": "TODO 3: implement the per-case circuit breaker"
    },
    {
      "id": "5",
      "label": "TODO 4: implement scoped kill switches"
    },
    {
      "id": "6",
      "label": "TODO 5: verify signed analyst approvals"
    },
    {
      "id": "7",
      "label": "TODO 6: implement autonomy graduation"
    },
    {
      "id": "8",
      "label": "TODO 7: verify the audit hash chain"
    },
    {
      "id": "9",
      "label": "TODO 8: implement model routing"
    },
    {
      "id": "10",
      "label": "Run all demos and publish a one-week writeup"
    }
  ],
  "lab2": [
    {
      "id": "1",
      "label": "Build the 500+ case evaluation dataset"
    },
    {
      "id": "2",
      "label": "Implement direct and indirect injection defenses"
    },
    {
      "id": "3",
      "label": "Implement PII and secret egress scanning"
    },
    {
      "id": "4",
      "label": "Log evaluation results to MLflow and gate releases in CI"
    },
    {
      "id": "5",
      "label": "Run a 5% Argo Rollouts canary with automatic rollback"
    },
    {
      "id": "6",
      "label": "Publish a one-week writeup"
    }
  ],
  "lab3": [
    {
      "id": "1",
      "label": "Prepare synthetic SOC training and held-out data"
    },
    {
      "id": "2",
      "label": "Run SFT, interrupt it, and resume from a checkpoint"
    },
    {
      "id": "3",
      "label": "Run RLVR with a sandboxed verifier"
    },
    {
      "id": "4",
      "label": "Observe reward hacking and fix the verifier"
    },
    {
      "id": "5",
      "label": "Distill a smaller model and compare quality"
    },
    {
      "id": "6",
      "label": "Serve with vLLM and load-test time to first token"
    },
    {
      "id": "7",
      "label": "Configure KEDA scale-to-zero and the paging alert"
    },
    {
      "id": "8",
      "label": "Publish throughput and cost per resolved case"
    },
    {
      "id": "9",
      "label": "Publish a one-week writeup"
    }
  ],
  "failure": [
    {
      "id": "1",
      "label": "Record a healthy baseline and define abort conditions"
    },
    {
      "id": "2",
      "label": "Stop one kind worker and observe recovery"
    },
    {
      "id": "3",
      "label": "Exhaust a bounded test volume"
    },
    {
      "id": "4",
      "label": "Interrupt network access between services"
    },
    {
      "id": "5",
      "label": "Restore the stack and verify audit logs"
    },
    {
      "id": "6",
      "label": "Publish a postmortem with SLO impact"
    },
    {
      "id": "7",
      "label": "Complete mock interviews and polish the portfolio"
    }
  ]
};

export default function Checklist({ lab, items: given }: { lab: string; items?: Item[] }) {
  const items = given ?? all[lab] ?? []
  const storageKey = 'hyperscale-prep:labs:' + lab
  const [checked, setChecked] = useState<Record<string, boolean>>({})

  useEffect(() => {
    const load = () => {
      try {
        const raw = window.localStorage.getItem(storageKey)
        setChecked(raw ? JSON.parse(raw) : {})
      } catch {
        setChecked({})
      }
    }
    load()
    window.addEventListener('storage', load)
    return () => window.removeEventListener('storage', load)
  }, [storageKey])

  const save = (next: Record<string, boolean>) => {
    setChecked(next)
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(next))
    } catch {
      // Keep the in-memory state if browser storage is unavailable.
    }
  }

  const done = items.filter((item) => checked[item.id]).length
  return (
    <div style={{ border: '1px solid rgba(128,128,128,.35)', borderRadius: 8, padding: '12px 16px', margin: '16px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, marginBottom: 8 }}>
        <strong>{done} of {items.length} complete</strong>
        <button type="button" onClick={() => save({})} style={{ background: 'transparent', border: 0, color: 'inherit', textDecoration: 'underline', cursor: 'pointer' }}>
          Reset
        </button>
      </div>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {items.map((item) => (
          <li key={item.id} style={{ margin: '6px 0' }}>
            <label style={{ display: 'flex', gap: 10, alignItems: 'flex-start', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={!!checked[item.id]}
                onChange={(e) => save({ ...checked, [item.id]: e.target.checked })}
                style={{ marginTop: 5 }}
              />
              <span style={{ textDecoration: checked[item.id] ? 'line-through' : 'none', opacity: checked[item.id] ? 0.65 : 1 }}>
                {item.label}
              </span>
            </label>
          </li>
        ))}
      </ul>
    </div>
  )
}
