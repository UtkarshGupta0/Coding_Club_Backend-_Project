
import re
import argparse
from collections import defaultdict, Counter
import matplotlib.pyplot as plt
import seaborn as sns

#Regular Expression patterns for different log line formats.

API_LOG_RE = re.compile(
    r'^(?P<timestamp>\d{4}/\d{2}/\d{2}\s\d{2}:\d{2}:\d{2})\s'
    r'\[(?P<ip_address>.*?)\]\s'
    r'(?P<http_method>POST|GET)\s'
    r'(?P<endpoint>/\S*)\s'
    r'(?P<status_code>\d{3})\s'
    r'(?P<response_time>[\d.]+)(?P<time_unit>\w{1,2}s)$'
)

ALGO_LOG_RE = re.compile(r'---\sUsing\s(?P<algorithm>.*?)\sStrategy')

GEN_COMPLETE_RE = re.compile(
    r'---\sGeneration\sComplete:\sFound\s(?P<found>\d+)\s'
    r'timetables.*?returning\s(?P<returned>\d+)\.'
)

#Parsing the data (the timetable.log file should be in the same folder with tha name timetable)

def parse_log_file(timetable):
    parsed_data = []
    try:
        with open(timetable, 'r') as f:
            for line in f:
                # Attempt to match each line against the patterns patterns
                api_match = API_LOG_RE.match(line)
                algo_match = ALGO_LOG_RE.search(line)
                gen_match = GEN_COMPLETE_RE.search(line)

                if api_match:
                    entry = api_match.groupdict()
                    entry['type'] = 'api_call'
                    entry['status_code'] = int(entry['status_code'])
                    entry['response_time'] = float(entry['response_time'])
                    parsed_data.append(entry)
                elif algo_match:
                    entry = algo_match.groupdict()
                    entry['type'] = 'algorithm_usage'
                    parsed_data.append(entry)
                elif gen_match:
                    entry = gen_match.groupdict()
                    entry['type'] = 'generation_result'
                    entry['found'] = int(entry['found'])
                    entry['returned'] = int(entry['returned'])
                    parsed_data.append(entry)

    except FileNotFoundError:
        print(f"Error: The file '{timetable}' was not found.")
        return
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return

    return parsed_data

    #Calculation of metrics

def calculate_metrics(data):
        endpoint_counts = Counter()
        status_code_counts = Counter()
        algorithm_usage = Counter()
        performance_data = defaultdict(list)
        total_timetables_found = 0
        total_timetables_returned = 0

        for entry in data:
            if entry['type'] == 'api_call':
                endpoint = entry['endpoint']
                status = entry['status_code']
                
                endpoint_counts[endpoint] += 1
                status_code_counts[status] += 1

                # Normalize response time to ms
                response_time_ms = entry['response_time']
                if entry['time_unit'] == 'µs':
                    response_time_ms /= 1000.0
                
                performance_data[endpoint].append(response_time_ms)

            elif entry['type'] == 'algorithm_usage':
                algorithm_usage[entry['algorithm']] += 1
            
            elif entry['type'] == 'generation_result':
                total_timetables_found += entry['found']
                total_timetables_returned += entry['returned']

        # Calculate performance statistics 
        performance_summary = {}
        for endpoint, times in performance_data.items():
            if times:
                performance_summary[endpoint] = {
                    'count': len(times),
                    'min_time_ms': min(times),
                    'avg_time_ms': sum(times) / len(times),
                    'max_time_ms': max(times),
                }

        return {
            'endpoint_counts': endpoint_counts,
            'status_code_counts': status_code_counts,
            'algorithm_usage': algorithm_usage,
            'performance_summary': performance_summary,
            'total_timetables_found': total_timetables_found,
            'total_timetables_returned': total_timetables_returned,
            }

#Generating The report

def generate_report(metrics, requested_reports):
   
    print("\n" + "="*50)
    print("Timetable Generator Log Analysis Report")
    print("="*50 + "\n")

    if not requested_reports or 'all' in requested_reports or 'usage' in requested_reports:
        print("-" * 20 + " API Usage Summary " + "-" * 20)
        print(f"{'Endpoint':<20} | {'Request Count':>15}")
        print("-" * 50)
        for endpoint, count in metrics['endpoint_counts'].most_common():
            print(f"{endpoint:<20} | {count:>15}")
        print("\n")

        print("-" * 18 + " HTTP Status Code Summary " + "-" * 17)
        print(f"{'Status Code':<20} | {'Count':>15}")
        print("-" * 50)
        for code, count in metrics['status_code_counts'].most_common():
            print(f"{str(code):<20} | {count:>15}")
        print("\n")

    if not requested_reports or 'all' in requested_reports or 'performance' in requested_reports:
        print("-" * 18 + " API Performance Summary " + "-" * 17)
        print(f"{'Endpoint':<20} | {'Count':>8} | {'Min (ms)':>10} | {'Avg (ms)':>10} | {'Max (ms)':>10}")
        print("-" * 70)
        for endpoint, stats in sorted(metrics['performance_summary'].items()):
            print(f"{endpoint:<20} | {stats['count']:>8} | {stats['min_time_ms']:>10.3f} | "
                  f"{stats['avg_time_ms']:>10.3f} | {stats['max_time_ms']:>10.3f}")
        print("\n")

    if not requested_reports or 'all' in requested_reports or 'generator' in requested_reports:
        print("-" * 15 + " Timetable Generation Insights " + "-" * 14)
        print("Algorithm Usage Distribution:")
        for algo, count in metrics['algorithm_usage'].most_common():
            print(f"  - {algo}: {count} times")
        print(f"\nTotal Timetables Found in Pool: {metrics['total_timetables_found']}")
        print(f"Total Timetables Returned to Users: {metrics['total_timetables_returned']}")
        print("\n")

# Visualisation 

def create_visualizations(metrics):
    sns.set_theme(style="whitegrid")

    #Bar Chart for Endpoint Popularity
    endpoints = [item for item in metrics['endpoint_counts'].most_common()]
    counts = [item for item in metrics['endpoint_counts'].most_common()]
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x=counts, y=endpoints, palette="viridis", hue=endpoints, legend=False)
    plt.title('API Endpoint Popularity', fontsize=16)
    plt.xlabel('Number of Requests', fontsize=12)
    plt.ylabel('Endpoint', fontsize=12)
    plt.tight_layout()
    plt.savefig('endpoint_popularity.png')
    print("Saved endpoint popularity chart to 'endpoint_popularity.png'")

    #Pie Chart for Algorithm Usage
    algos = list(metrics['algorithm_usage'].keys())
    usage = list(metrics['algorithm_usage'].values())

    if algos:
        plt.figure(figsize=(8, 8))
        plt.pie(usage, labels=algos, autopct='%1.1f%%', startangle=140,
                colors=sns.color_palette("pastel"))
        plt.title('Timetable Generation Algorithm Usage', fontsize=16)
        plt.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
        plt.savefig('algorithm_usage.png')
        print("Saved algorithm usage chart to 'algorithm_usage.png'")