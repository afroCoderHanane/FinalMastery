#!/usr/bin/env python3
"""
Deployment Environment Analysis - Visualization Script
Generates comparison charts for LocalStack vs AWS deployment environments.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Set style for professional charts
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.size'] = 11
plt.rcParams['axes.titleweight'] = 'bold'

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

def load_data():
    """Load stats from both environments."""
    local_stats = pd.read_csv(os.path.join(OUTPUT_DIR, 'results_local_s3_stats.csv'))
    aws_stats = pd.read_csv(os.path.join(OUTPUT_DIR, 'results_aws_stats.csv'))
    
    local_history = pd.read_csv(os.path.join(OUTPUT_DIR, 'results_local_s3_stats_history.csv'))
    aws_history = pd.read_csv(os.path.join(OUTPUT_DIR, 'results_aws_stats_history.csv'))
    
    return local_stats, aws_stats, local_history, aws_history


def plot_response_time_comparison(local_stats, aws_stats):
    """Bar chart comparing response time percentiles."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Get aggregated row
    local_agg = local_stats[local_stats['Name'] == 'Aggregated'].iloc[0]
    aws_agg = aws_stats[aws_stats['Name'] == 'Aggregated'].iloc[0]
    
    percentiles = ['50%', '95%', '99%']
    local_values = [float(local_agg[p]) for p in percentiles]
    aws_values = [float(aws_agg[p]) for p in percentiles]
    
    x = np.arange(len(percentiles))
    width = 0.35
    
    bars1 = ax.bar(x - width/2, local_values, width, label='LocalStack', color='#2ecc71', edgecolor='white')
    bars2 = ax.bar(x + width/2, aws_values, width, label='AWS (EC2 t2.micro)', color='#e74c3c', edgecolor='white')
    
    ax.set_ylabel('Response Time (ms)', fontweight='bold')
    ax.set_xlabel('Percentile', fontweight='bold')
    ax.set_title('Response Time Comparison: LocalStack vs AWS', fontsize=14, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(['Median (P50)', '95th Percentile', '99th Percentile'])
    ax.legend(loc='upper left')
    
    # Add value labels on bars
    for bar in bars1:
        height = bar.get_height()
        ax.annotate(f'{height:.0f}ms', xy=(bar.get_x() + bar.get_width()/2, height),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=10)
    for bar in bars2:
        height = bar.get_height()
        ax.annotate(f'{height:.0f}ms', xy=(bar.get_x() + bar.get_width()/2, height),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=10)
    
    ax.set_ylim(0, max(aws_values) * 1.2)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'response_time_comparison.png'), dpi=150, bbox_inches='tight')
    print("✓ Generated response_time_comparison.png")
    plt.close()


def plot_throughput_comparison(local_stats, aws_stats):
    """Bar chart comparing throughput (RPS)."""
    fig, ax = plt.subplots(figsize=(8, 5))
    
    local_agg = local_stats[local_stats['Name'] == 'Aggregated'].iloc[0]
    aws_agg = aws_stats[aws_stats['Name'] == 'Aggregated'].iloc[0]
    
    environments = ['LocalStack\n(Docker)', 'AWS\n(EC2 t2.micro)']
    throughputs = [float(local_agg['Requests/s']), float(aws_agg['Requests/s'])]
    colors = ['#2ecc71', '#e74c3c']
    
    bars = ax.bar(environments, throughputs, color=colors, edgecolor='white', width=0.5)
    
    ax.set_ylabel('Requests per Second (RPS)', fontweight='bold')
    ax.set_title('Throughput Comparison', fontsize=14, pad=15)
    
    for bar, val in zip(bars, throughputs):
        ax.annotate(f'{val:.2f} RPS', xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                    xytext=(0, 5), textcoords="offset points", ha='center', va='bottom', 
                    fontsize=12, fontweight='bold')
    
    ax.set_ylim(0, max(throughputs) * 1.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'throughput_comparison.png'), dpi=150, bbox_inches='tight')
    print("✓ Generated throughput_comparison.png")
    plt.close()


def plot_latency_over_time(local_history, aws_history):
    """Line chart showing latency over time for both environments."""
    fig, ax = plt.subplots(figsize=(10, 5))
    
    # Normalize timestamps to start from 0
    local_time = range(len(local_history))
    aws_time = range(len(aws_history))
    
    ax.plot(local_time, local_history['Total Median Response Time'], 
            marker='o', linewidth=2, markersize=6, color='#2ecc71', label='LocalStack (P50)')
    ax.plot(aws_time, aws_history['Total Median Response Time'], 
            marker='s', linewidth=2, markersize=6, color='#e74c3c', label='AWS (P50)')
    
    ax.set_xlabel('Test Duration (intervals)', fontweight='bold')
    ax.set_ylabel('Median Response Time (ms)', fontweight='bold')
    ax.set_title('Latency Trend During Load Test', fontsize=14, pad=15)
    ax.legend()
    ax.set_ylim(0, None)
    
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'latency_over_time.png'), dpi=150, bbox_inches='tight')
    print("✓ Generated latency_over_time.png")
    plt.close()


def plot_environment_tradeoffs():
    """Radar chart showing environment trade-offs."""
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    
    categories = ['Speed\n(Response)', 'Throughput', 'Cost\nEfficiency', 'Realism', 'Setup\nTime', 'Offline\nCapable']
    N = len(categories)
    
    # Scores out of 10 (higher is better)
    localstack_scores = [9, 8, 10, 5, 9, 10]  # Fast, high throughput, free, less realistic, quick setup, offline
    aws_scores = [4, 5, 3, 10, 4, 1]  # Slower, lower throughput, costs credits, realistic, longer setup, needs internet
    
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += angles[:1]
    
    localstack_scores += localstack_scores[:1]
    aws_scores += aws_scores[:1]
    
    ax.plot(angles, localstack_scores, 'o-', linewidth=2, label='LocalStack', color='#2ecc71')
    ax.fill(angles, localstack_scores, alpha=0.25, color='#2ecc71')
    ax.plot(angles, aws_scores, 's-', linewidth=2, label='AWS (EC2)', color='#e74c3c')
    ax.fill(angles, aws_scores, alpha=0.25, color='#e74c3c')
    
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10)
    ax.set_ylim(0, 10)
    ax.set_title('Environment Trade-off Analysis', fontsize=14, pad=25, fontweight='bold')
    ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1.1))
    
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'environment_tradeoffs.png'), dpi=150, bbox_inches='tight')
    print("✓ Generated environment_tradeoffs.png")
    plt.close()


def plot_error_rate_comparison(local_stats, aws_stats):
    """Pie charts showing error rates."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    
    local_agg = local_stats[local_stats['Name'] == 'Aggregated'].iloc[0]
    aws_agg = aws_stats[aws_stats['Name'] == 'Aggregated'].iloc[0]
    
    for ax, stats, title, color in [
        (axes[0], local_agg, 'LocalStack', '#2ecc71'),
        (axes[1], aws_agg, 'AWS (EC2)', '#e74c3c')
    ]:
        total = int(stats['Request Count'])
        failures = int(stats['Failure Count'])
        success = total - failures
        
        if total > 0:
            sizes = [success, failures]
            labels = [f'Success\n({success})', f'Failures\n({failures})']
            colors_pie = [color, '#95a5a6']
            explode = (0, 0.05) if failures > 0 else (0, 0)
            
            ax.pie(sizes, explode=explode, labels=labels, colors=colors_pie, autopct='%1.1f%%',
                   shadow=False, startangle=90)
        
        ax.set_title(title, fontsize=12, fontweight='bold')
    
    fig.suptitle('Request Success Rate Comparison', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'error_rate_comparison.png'), dpi=150, bbox_inches='tight')
    print("✓ Generated error_rate_comparison.png")
    plt.close()


def main():
    print("=" * 50)
    print("Deployment Analysis - Generating Visualizations")
    print("=" * 50)
    
    local_stats, aws_stats, local_history, aws_history = load_data()
    
    plot_response_time_comparison(local_stats, aws_stats)
    plot_throughput_comparison(local_stats, aws_stats)
    plot_latency_over_time(local_history, aws_history)
    plot_environment_tradeoffs()
    plot_error_rate_comparison(local_stats, aws_stats)
    
    print("=" * 50)
    print("All visualizations generated successfully!")
    print(f"Output directory: {OUTPUT_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()
