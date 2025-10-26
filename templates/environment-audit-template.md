# 30-Minute Environment Realism Audit

Use this template before your next chaos experiment to identify gaps between your test environment and production.

## How to Use This Template

1. Fill out each section with data from both environments
2. Rate each gap: **High** (invalidates test), **Medium** (worth noting), **Low** (acceptable)
3. Decide your action: Fix it, document it, test differently, or accept it
4. Review with your team before running the chaos experiment

---

## Audit Information

**Date:** YYYY-MM-DD  
**Auditor:** [Your Name]  
**Test Environment:** [staging/QA/etc]  
**Chaos Experiment:** [Brief description of what you're testing]  
**Expected Test Date:** YYYY-MM-DD

---

## Gap 1: Traffic Realism

### Questions to Answer
- What's production's baseline RPS during normal hours?
- What's the peak RPS during high-traffic events?
- How long do traffic spikes typically last?
- Does your load test include spikes or just steady state?

### Production State
**Baseline RPS:**  
**Peak RPS:**  
**Spike Duration:**  
**Traffic Pattern:** [steady/bursty/seasonal]

### Test Environment State
**Load Test RPS:**  
**Spike Simulation:** [yes/no]  
**Test Duration:**  
**Pattern Match:** [matches/doesn't match production]

### Gap Assessment
**Risk Level:** [High/Medium/Low]  
**Impact:** [What could this gap hide?]  
**Action:** [Fix/Document/Test Differently/Accept]  
**Notes:**

---

## Gap 2: Dependency Realism

### Questions to Answer
- Which external dependencies does this experiment touch?
- Are you hitting real services or mocks?
- If mocks, do they simulate realistic behavior under stress?
- Do they include rate limits, timeouts, and errors?

### Critical Dependencies

#### Dependency 1: [Name]
**Production:**  
- Service type: [API/database/message queue/etc]
- Rate limit: [requests per second/minute]
- Typical latency: [p50, p99]
- Error rate: [%]

**Test Environment:**  
- Using: [real service/mock/stub]
- Simulated rate limit: [yes/no, value]
- Simulated latency: [yes/no, value]
- Simulated errors: [yes/no, types]

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

#### Dependency 2: [Name]
[Repeat above structure for each critical dependency]

---

## Gap 3: Data Realism

### Questions to Answer
- What's the row count for critical tables in production?
- What's the distribution (hot keys, tenant skew)?
- Does test environment data reflect production patterns?

### Critical Tables

#### Table 1: [Name]
**Production:**  
- Row count: 
- Top tenant/key distribution: [e.g., "80% traffic hits 20% of records"]
- Data age: [how far back does history go?]

**Test Environment:**  
- Row count:
- Distribution match: [yes/no]
- Data age:

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

#### Table 2: [Name]
[Repeat above structure for each critical table]

---

## Gap 4: Configuration Realism

### Questions to Answer
- Are timeouts identical across environments?
- Do connection pools match?
- Are retry policies the same?
- Do circuit breakers have the same thresholds?

### Critical Configurations

#### Database Connection Pool
**Production:**  
- Max connections:
- Timeout:
- Idle timeout:

**Test Environment:**  
- Max connections:
- Timeout:
- Idle timeout:

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

#### HTTP Client Settings
**Production:**  
- Connection timeout:
- Read timeout:
- Max retries:
- Retry backoff:

**Test Environment:**  
- Connection timeout:
- Read timeout:
- Max retries:
- Retry backoff:

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

#### Circuit Breaker Thresholds
**Production:**  
- Failure threshold:
- Timeout:
- Half-open attempts:

**Test Environment:**  
- Failure threshold:
- Timeout:
- Half-open attempts:

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

---

## Gap 5: Temporal Realism

### Questions to Answer
- When does production typically fail?
- Are there maintenance windows that affect performance?
- Do batch jobs run during your test window?
- When was the last incident and what time did it happen?

### Production Timing Patterns
**Common failure windows:**  
**Batch job schedule:**  
**Maintenance windows:**  
**Cache warming schedule:**  
**Recent incident times:**

### Test Schedule
**Planned test time:**  
**Day of week:**  
**Conflicts with production patterns:** [yes/no]

**Risk Level:** [High/Medium/Low]  
**Action:**  
**Notes:**

---

## Summary and Decision

### High-Risk Gaps Found
[List gaps rated as High risk]

### Mitigation Plan
[What you're doing about each high-risk gap]

### Test Hypothesis Adjustment
**Original hypothesis:**  
[What you thought you'd learn]

**Adjusted hypothesis:**  
[What you'll actually learn given the gaps you found]

### Go/No-Go Decision
**Proceed with test:** [Yes/No]  
**Rationale:**

### Sign-off
**Auditor:** [Name]  
**Tech Lead:** [Name]  
**Date:** YYYY-MM-DD

---

## Post-Test Follow-up

After your chaos experiment, come back and answer:
- Did any environment gaps affect the results?
- Were there gaps we missed in the audit?
- What would we check differently next time?

**Actual outcome:**  
**Gap impact:**  
**Lessons learned:**
