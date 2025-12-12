import pandas as pd
import matplotlib.pyplot as plt
import sys
import os

def analyze_results(file_path, output_dir):
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    df = pd.read_csv(file_path)
    
    # Example: Plot Response Time vs Time
    plt.figure(figsize=(10, 6))
    plt.plot(df['Timestamp'], df['95%'], label='95th Percentile Response Time')
    plt.plot(df['Timestamp'], df['Median Response Time'], label='Median Response Time')
    plt.xlabel('Time')
    plt.ylabel('Response Time (ms)')
    plt.title('Response Time Over Time')
    plt.legend()
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, 'response_time.png'))
    print(f"Saved response_time.png to {output_dir}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python analyze.py <locust_stats_history.csv> <output_dir>")
        sys.exit(1)
    
    analyze_results(sys.argv[1], sys.argv[2])
