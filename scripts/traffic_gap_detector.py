#!/usr/bin/env python3
"""
Traffic Pattern Gap Detector

Compares production traffic patterns against load test configurations
to identify gaps in traffic realism.

Caution: This is a simplified example for illustration purposes only. Not production ready.

Usage:
    python traffic_gap_detector.py --prod-metrics metrics.json --load-test load_test_config.yaml
"""

import json
import yaml
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Tuple


class TrafficGapDetector:
    def __init__(self, prod_metrics: Dict, load_test_config: Dict):
        self.prod_metrics = prod_metrics
        self.load_test_config = load_test_config
        self.gaps = []

    def analyze(self) -> List[Dict]:
        """Run all gap detection checks"""
        self._check_spike_simulation()
        self._check_traffic_distribution()
        self._check_sustained_load()
        self._check_ramp_up_pattern()
        return self.gaps

    def _check_spike_simulation(self):
        """Check if load test simulates production traffic spikes"""
        prod_baseline = self.prod_metrics.get('baseline_rps', 0)
        prod_peak = self.prod_metrics.get('peak_rps', 0)
        
        test_max_rps = self.load_test_config.get('max_rps', 0)
        test_includes_spikes = self.load_test_config.get('spike_config', {}).get('enabled', False)
        
        spike_ratio = prod_peak / prod_baseline if prod_baseline > 0 else 0
        
        if not test_includes_spikes and spike_ratio > 1.5:
            self.gaps.append({
                'type': 'Traffic Spike',
                'severity': 'HIGH',
                'description': f'Production spikes to {spike_ratio:.1f}x baseline, but load test runs steady state',
                'production_value': f'{prod_peak} RPS peak ({spike_ratio:.1f}x baseline)',
                'test_value': f'{test_max_rps} RPS steady state',
                'recommendation': 'Add spike simulation to load test config',
                'impact': 'May miss connection pool exhaustion, queue buildup, or timeout issues during spikes'
            })
        elif test_includes_spikes:
            test_spike_ratio = self.load_test_config['spike_config'].get('multiplier', 1)
            if abs(test_spike_ratio - spike_ratio) > 0.5:
                self.gaps.append({
                    'type': 'Traffic Spike Ratio Mismatch',
                    'severity': 'MEDIUM',
                    'description': f'Production spikes to {spike_ratio:.1f}x but test spikes to {test_spike_ratio:.1f}x',
                    'production_value': f'{spike_ratio:.1f}x baseline',
                    'test_value': f'{test_spike_ratio:.1f}x baseline',
                    'recommendation': 'Adjust spike multiplier to match production ratio',
                    'impact': 'Spike behavior may differ between test and production'
                })

    def _check_traffic_distribution(self):
        """Check if traffic is distributed across endpoints like production"""
        prod_distribution = self.prod_metrics.get('endpoint_distribution', {})
        test_distribution = self.load_test_config.get('endpoint_distribution', {})
        
        if not prod_distribution:
            return
        
        significant_gaps = []
        for endpoint, prod_pct in prod_distribution.items():
            test_pct = test_distribution.get(endpoint, 0)
            if abs(prod_pct - test_pct) > 10:  # More than 10% difference
                significant_gaps.append(f"{endpoint}: {prod_pct}% prod vs {test_pct}% test")
        
        if significant_gaps:
            self.gaps.append({
                'type': 'Traffic Distribution',
                'severity': 'MEDIUM',
                'description': 'Load test traffic distribution differs from production',
                'production_value': str(prod_distribution),
                'test_value': str(test_distribution),
                'recommendation': 'Adjust load test to match production endpoint distribution',
                'impact': 'Hot paths in production may not be stressed in test',
                'details': significant_gaps
            })

    def _check_sustained_load(self):
        """Check if test duration matches production load patterns"""
        prod_peak_duration = self.prod_metrics.get('peak_duration_minutes', 0)
        test_duration = self.load_test_config.get('duration_minutes', 0)
        
        if prod_peak_duration > test_duration * 1.5:
            self.gaps.append({
                'type': 'Test Duration',
                'severity': 'MEDIUM',
                'description': 'Test duration shorter than production peak periods',
                'production_value': f'{prod_peak_duration} minutes',
                'test_value': f'{test_duration} minutes',
                'recommendation': 'Extend test duration or focus on shorter spike windows',
                'impact': 'May miss gradual degradation or memory leaks during sustained load'
            })

    def _check_ramp_up_pattern(self):
        """Check if ramp-up matches production patterns"""
        prod_ramp = self.prod_metrics.get('ramp_up_seconds', 0)
        test_ramp = self.load_test_config.get('ramp_up_seconds', 0)
        
        # Production often has sudden spikes (email campaigns, sales)
        # If prod ramps fast and test ramps slow, we miss sudden load scenarios
        if prod_ramp < 60 and test_ramp > 300:  # Prod spikes in <1min, test ramps over 5min
            self.gaps.append({
                'type': 'Ramp-Up Pattern',
                'severity': 'HIGH',
                'description': 'Production spikes suddenly, test ramps gradually',
                'production_value': f'{prod_ramp} seconds',
                'test_value': f'{test_ramp} seconds',
                'recommendation': 'Reduce ramp-up time to simulate sudden traffic spikes',
                'impact': 'May miss cold start issues, connection storms, or sudden queue buildup'
            })

    def print_report(self):
        """Print gap analysis report"""
        if not self.gaps:
            print("✓ No significant traffic realism gaps detected")
            return
        
        print("\n" + "="*80)
        print("TRAFFIC REALISM GAP ANALYSIS")
        print("="*80 + "\n")
        
        high_severity = [g for g in self.gaps if g['severity'] == 'HIGH']
        medium_severity = [g for g in self.gaps if g['severity'] == 'MEDIUM']
        
        if high_severity:
            print("HIGH SEVERITY GAPS (likely to invalidate test results):")
            print("-" * 80)
            for gap in high_severity:
                self._print_gap(gap)
        
        if medium_severity:
            print("\nMEDIUM SEVERITY GAPS (worth documenting):")
            print("-" * 80)
            for gap in medium_severity:
                self._print_gap(gap)
        
        print("\n" + "="*80)
        print(f"SUMMARY: {len(high_severity)} high, {len(medium_severity)} medium severity gaps")
        print("="*80 + "\n")

    def _print_gap(self, gap: Dict):
        """Print individual gap details"""
        print(f"\n[{gap['severity']}] {gap['type']}")
        print(f"  Description: {gap['description']}")
        print(f"  Production:  {gap['production_value']}")
        print(f"  Test:        {gap['test_value']}")
        print(f"  Impact:      {gap['impact']}")
        print(f"  Action:      {gap['recommendation']}")
        if 'details' in gap:
            print(f"  Details:")
            for detail in gap['details']:
                print(f"    - {detail}")


def load_prod_metrics(filepath: str) -> Dict:
    """Load production metrics from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def load_test_config(filepath: str) -> Dict:
    """Load load test config from YAML file"""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(
        description='Detect gaps between production traffic and load test configuration'
    )
    parser.add_argument(
        '--prod-metrics',
        required=True,
        help='Path to production metrics JSON file'
    )
    parser.add_argument(
        '--load-test',
        required=True,
        help='Path to load test configuration YAML file'
    )
    
    args = parser.parse_args()
    
    try:
        prod_metrics = load_prod_metrics(args.prod_metrics)
        load_test_config = load_test_config(args.load_test)
        
        detector = TrafficGapDetector(prod_metrics, load_test_config)
        detector.analyze()
        detector.print_report()
        
        # Exit with error code if high severity gaps found
        high_severity_count = sum(1 for g in detector.gaps if g['severity'] == 'HIGH')
        exit(0 if high_severity_count == 0 else 1)
        
    except FileNotFoundError as e:
        print(f"Error: {e}")
        exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        exit(1)


if __name__ == '__main__':
    main()
