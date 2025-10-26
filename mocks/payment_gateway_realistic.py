"""
Realistic Payment Gateway Mock Configuration

Caution: This is a simplified example for illustration purposes only. Not production ready.

This mock simulates realistic payment gateway behavior including:
- Rate limiting (100 TPS throttling)
- Tail latency (p99 2+ seconds)
- Error scenarios
- Timeout behavior

Use this instead of happy-path stubs that always return success in 50ms.
"""

from flask import Flask, request, jsonify
import time
import random
from datetime import datetime, timedelta
from collections import defaultdict

app = Flask(__name__)

# Configuration - adjust to match your real gateway's behavior
RATE_LIMIT_TPS = 100
RATE_LIMIT_WINDOW_SECONDS = 1
BASE_LATENCY_MS = 150
P99_LATENCY_MS = 2000
ERROR_RATE_PERCENT = 2

# Track request counts for rate limiting
request_counts = defaultdict(list)


def check_rate_limit():
    """Simulate rate limiting like real payment gateway"""
    now = datetime.now()
    window_start = now - timedelta(seconds=RATE_LIMIT_WINDOW_SECONDS)
    
    # Clean old requests
    request_counts['requests'] = [
        ts for ts in request_counts['requests'] 
        if ts > window_start
    ]
    
    # Check if we're over limit
    if len(request_counts['requests']) >= RATE_LIMIT_TPS:
        return False
    
    # Record this request
    request_counts['requests'].append(now)
    return True


def simulate_latency():
    """Simulate realistic latency with tail behavior"""
    # 95% of requests: base latency with some jitter
    # 5% of requests: tail latency (cache miss, db query, etc)
    if random.random() < 0.95:
        latency = random.uniform(BASE_LATENCY_MS * 0.8, BASE_LATENCY_MS * 1.2)
    else:
        latency = random.uniform(BASE_LATENCY_MS, P99_LATENCY_MS)
    
    time.sleep(latency / 1000.0)


def should_error():
    """Simulate realistic error rate"""
    return random.random() < (ERROR_RATE_PERCENT / 100)


@app.route('/payment/authorize', methods=['POST'])
def authorize_payment():
    """Mock payment authorization endpoint"""
    
    # Rate limiting - return 429 if over limit
    if not check_rate_limit():
        return jsonify({
            'error': 'rate_limit_exceeded',
            'message': 'Too many requests. Rate limit: 100 TPS',
            'retry_after': 1
        }), 429
    
    # Simulate realistic latency
    simulate_latency()
    
    # Simulate errors
    if should_error():
        error_type = random.choice([
            ('gateway_timeout', 504, 'Upstream payment processor timeout'),
            ('insufficient_funds', 402, 'Insufficient funds'),
            ('card_declined', 402, 'Card declined by issuer'),
            ('network_error', 503, 'Network error communicating with processor')
        ])
        return jsonify({
            'error': error_type[0],
            'message': error_type[2]
        }), error_type[1]
    
    # Success response
    return jsonify({
        'transaction_id': f'txn_{int(time.time())}_{random.randint(1000, 9999)}',
        'status': 'authorized',
        'amount': request.json.get('amount', 0),
        'currency': request.json.get('currency', 'USD'),
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/payment/capture', methods=['POST'])
def capture_payment():
    """Mock payment capture endpoint"""
    
    if not check_rate_limit():
        return jsonify({
            'error': 'rate_limit_exceeded',
            'message': 'Too many requests. Rate limit: 100 TPS',
            'retry_after': 1
        }), 429
    
    simulate_latency()
    
    if should_error():
        return jsonify({
            'error': 'capture_failed',
            'message': 'Failed to capture authorized payment'
        }), 500
    
    return jsonify({
        'transaction_id': request.json.get('transaction_id'),
        'status': 'captured',
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/payment/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    current_rps = len(request_counts['requests'])
    return jsonify({
        'status': 'healthy',
        'current_rps': current_rps,
        'rate_limit': RATE_LIMIT_TPS,
        'utilization_percent': (current_rps / RATE_LIMIT_TPS) * 100
    }), 200


if __name__ == '__main__':
    print("="*60)
    print("REALISTIC PAYMENT GATEWAY MOCK")
    print("="*60)
    print(f"Rate Limit: {RATE_LIMIT_TPS} TPS")
    print(f"Base Latency: {BASE_LATENCY_MS}ms")
    print(f"P99 Latency: {P99_LATENCY_MS}ms")
    print(f"Error Rate: {ERROR_RATE_PERCENT}%")
    print("="*60)
    print("\nBehavior:")
    print("- Returns 429 when rate limit exceeded (like real gateway)")
    print("- Simulates tail latency (p99 ~2s, like real gateway)")
    print("- Includes realistic error scenarios")
    print("- Tracks request rate per second")
    print("\nThis will expose issues that happy-path mocks hide:")
    print("- Retry storms when hitting rate limits")
    print("- Connection pool exhaustion during slow responses")
    print("- Timeout handling under tail latency")
    print("="*60)
    
    app.run(host='0.0.0.0', port=8080)
