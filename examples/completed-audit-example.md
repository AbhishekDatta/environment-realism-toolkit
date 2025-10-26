# Completed Environment Audit Example

This is a real audit we ran before testing our checkout resilience during Black Friday prep.

**Date:** 2024-11-08  
**Auditor:** Platform Team  
**Test Environment:** staging  
**Chaos Experiment:** Payment gateway failure injection during checkout  
**Expected Test Date:** 2024-11-12

---

## Gap 1: Traffic Realism

### Production State
**Baseline RPS:** 8,500  
**Peak RPS:** 18,200 (during email campaign sends)  
**Spike Duration:** 60-90 seconds  
**Traffic Pattern:** Steady baseline with sudden 2x spikes

### Test Environment State
**Load Test RPS:** 15,000 steady state  
**Spike Simulation:** No  
**Test Duration:** 10 minutes  
**Pattern Match:** Does NOT match production

### Gap Assessment
**Risk Level:** HIGH  
**Impact:** We're testing steady-state load, but production breaks during spikes. We might pass this test and still fail during Black Friday when the email campaign hits.  
**Action:** FIXED - Modified load test to spike from 7,500 to 16,000 RPS for 90 seconds (scaled to 50% of prod capacity)  
**Notes:** After fix, we discovered connection pool exhaustion during spikes that we never saw in steady-state testing. Increased pool size from 50 to 100.

---

## Gap 2: Dependency Realism

### Payment Gateway
**Production:**  
- Service type: External payment processor API
- Rate limit: 100 TPS per account
- Typical latency: p50=150ms, p99=2000ms
- Error rate: ~2% (mostly timeouts and card declines)

**Test Environment:**  
- Using: Mock service (WireMock)
- Simulated rate limit: No
- Simulated latency: Fixed 50ms
- Simulated errors: No

**Risk Level:** HIGH  
**Action:** FIXED - Replaced WireMock with realistic mock that includes:
- 100 TPS throttling (returns 429)
- Variable latency (p50=150ms, p99=2s)
- 2% error rate (timeouts, declines)

**Notes:** Original test passed because mock never pushed back. Realistic mock exposed:
1. No circuit breaker configured
2. Retry storm when hitting rate limit
3. Connection pool holds during slow responses

We added circuit breaker and adjusted retry backoff. Would have learned none of this with the original mock.

---

## Gap 3: Data Realism

### Orders Table
**Production:**  
- Row count: 14.2M orders
- Top tenant distribution: 70% of orders belong to top 100 customers
- Data age: 3 years of history

**Test Environment:**  
- Row count: 400K orders
- Distribution match: No (evenly distributed across all customers)
- Data age: 6 months

**Risk Level:** MEDIUM  
**Action:** DOCUMENTED - We can't seed 14M orders in staging, but we documented the gap. Our test assumes queries perform similarly at 400K vs 14M rows.

**Notes:** After production deployment, we discovered checkout_history query was slower than expected due to index not being selective enough at scale. Test didn't catch this because dataset was too small. Next time, we'll seed at least 5M rows for checkout tests.

---

## Gap 4: Configuration Realism

### Database Connection Pool
**Production:**  
- Max connections: 100
- Timeout: 5 seconds
- Idle timeout: 30 seconds

**Test Environment:**  
- Max connections: 50
- Timeout: 30 seconds
- Idle timeout: 60 seconds

**Risk Level:** HIGH  
**Action:** FIXED - Matched staging config to production

### HTTP Client Settings
**Production:**  
- Connection timeout: 2 seconds
- Read timeout: 5 seconds
- Max retries: 3
- Retry backoff: Exponential (100ms, 200ms, 400ms)

**Test Environment:**  
- Connection timeout: 5 seconds
- Read timeout: 30 seconds
- Max retries: 3
- Retry backoff: Fixed (1 second)

**Risk Level:** HIGH  
**Action:** FIXED - Matched staging config to production

**Notes:** The 30-second timeout in staging meant our test never hit timeout failures that would have occurred in production with 5-second timeout. After matching configs, we found 3 slow queries that would have timed out in prod.

### Circuit Breaker Thresholds
**Production:**  
- Failure threshold: 50% errors over 10 seconds
- Timeout: 30 seconds
- Half-open attempts: 3

**Test Environment:**  
- Circuit breaker: NOT CONFIGURED

**Risk Level:** CRITICAL  
**Action:** FIXED - Added circuit breaker to staging with production settings

**Notes:** We literally didn't have a circuit breaker configured in staging. Our chaos test would have passed, then production would have melted down when the payment gateway failed because we'd retry forever. This gap alone justified the entire audit.

---

## Gap 5: Temporal Realism

### Production Timing Patterns
**Common failure windows:** 9-11 PM during batch jobs (order processing, inventory sync)  
**Batch job schedule:** Daily at 10 PM UTC  
**Maintenance windows:** Sunday 2-4 AM UTC (database backups)  
**Cache warming schedule:** After deployments (5-10 minute warm-up period)  
**Recent incident times:** 
- 2024-10-23 21:47 UTC (during batch job)
- 2024-11-01 14:23 UTC (during marketing campaign)

### Test Schedule
**Planned test time:** Tuesday, 2 PM UTC  
**Day of week:** Tuesday  
**Conflicts with production patterns:** No batch jobs, no campaigns

**Risk Level:** MEDIUM  
**Action:** RESCHEDULED - Moved test to 10:15 PM UTC on Thursday to overlap with batch job window

**Notes:** Our incident history shows most payment issues happen during batch processing when we're also processing high checkout volume. Testing at 2 PM on Tuesday misses this entirely. We rescheduled the test to run during batch jobs and found that connection pool exhaustion happens faster when competing with batch queries.

---

## Summary and Decision

### High-Risk Gaps Found
1. Traffic pattern (steady vs. spikes) - FIXED
2. Dependency behavior (perfect mock vs. realistic) - FIXED
3. Database timeout settings (30s vs 5s) - FIXED
4. Circuit breaker missing - FIXED
5. Test timing (quiet period vs. batch job window) - MITIGATED

### Mitigation Plan
- Modified load test to include realistic spikes
- Replaced perfect mock with realistic mock (rate limits, latency, errors)
- Matched database and HTTP client configs to production
- Added circuit breaker configuration
- Rescheduled test to overlap with batch processing window
- Documented data volume gap (can't fix, but know it's there)

### Test Hypothesis Adjustment
**Original hypothesis:**  
"Checkout remains available when payment gateway fails"

**Adjusted hypothesis:**  
"Checkout remains available when payment gateway fails during high-traffic spikes and batch processing windows, given staging's 400K order dataset (vs production's 14M)"

### Go/No-Go Decision
**Proceed with test:** Yes (after fixes)  
**Rationale:** High-risk gaps have been fixed. Medium-risk data volume gap is documented and acceptable for this experiment. Test now better reflects production conditions.

### Sign-off
**Auditor:** Platform Team  
**Tech Lead:** Sarah Chen  
**Date:** 2024-11-09

---

## Post-Test Follow-up

**Actual outcome:**  
Test identified multiple resilience gaps:
1. Missing circuit breaker (now fixed)
2. Retry storm during rate limiting (fixed with backoff)
3. Connection pool too small for spike + batch job combination (increased from 50 to 100)

**Gap impact:**  
The environment gaps we fixed made this test valuable. If we'd run the original test:
- Perfect mock would have hidden circuit breaker gap
- Steady-state load would have hidden connection pool issue during spikes
- Different timeouts would have hidden slow query problems
- Wrong timing would have missed batch job interference

**Lessons learned:**  
1. The audit took 45 minutes but saved us from a useless test
2. The "realistic mock" change was the biggest impact - exposed 3 issues the perfect mock hid
3. We should always test during batch job windows for database-heavy features
4. Data volume gap didn't affect this specific test, but we should seed more data for query performance tests

**Next time:**
- Run this audit before every major chaos experiment
- Build a library of realistic mocks for common dependencies
- Seed larger datasets for any test involving query performance
