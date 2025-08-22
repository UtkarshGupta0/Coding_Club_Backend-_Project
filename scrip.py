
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

HTTPS_LOG_RE = re.compile(r'(?P<http_method>POST|GET)\s')

ALGO_LOG_RE = re.compile(r'---\sUsing\s(?P<algorithm>.*?)\sStrategy')

USER_ID_LOG_RE = re.compile(r'router: /courses \[(?P<user_id>\w+)\]')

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
                user_match =  USER_ID_LOG_RE.search(line)
                https_match = HTTPS_LOG_RE.search(line)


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
                elif user_match:
                    entry = user_match.groupdict()
                    entry['type'] = 'unique_users'
                    parsed_data.append(entry)
                elif https_match:
                    entry = https_match.groupdict()
                    entry['type'] = 'http_method_counts'
                    parsed_data.append(entry)
                    
    except FileNotFoundError:
        print(f"Error: The file '{timetable}' was not found.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None

    return parsed_data

    #Calculation of metrics

def calculate_metrics(data):
        endpoint_counts = Counter()
        status_code_counts = Counter()
        algorithm_usage = Counter()
        performance_data = defaultdict(list)
        total_timetables_found = 0
        total_timetables_returned = 0
        http_method_counts = set()
        unique_users = set()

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
        
        #user id metrics
        users_by_year = Counter()
        for user_id in unique_users:
            year = user_id[:4]
            users_by_year[year] += 1

        #https method metrics
        for times_used in http_method_counts:
            times_used += 1 

        return {
            'endpoint_counts': endpoint_counts,
            'status_code_counts': status_code_counts,
            'algorithm_usage': algorithm_usage,
            'performance_summary': performance_summary,
            'total_timetables_found': total_timetables_found,
            'total_timetables_returned': total_timetables_returned,
            'http_method_counts': len(http_method_counts),
            'total_unique_users': len(unique_users),
            'users_by_year': users_by_year,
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

        print("-" * 20 + " HTTP Method Summary " + "-" * 21)
        print(f"{'HTTP Method':<20} | {'Request Count':>15}")
        print("-" * 50)
        print(f"{"POST":<20} |      ")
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

    if not requested_reports or 'all' in requested_reports or 'users' in requested_reports:
        print("-" * 22 + " User Insights " + "-" * 23)
        print(f"Total Unique Users: {metrics['total_unique_users']}\n")
        print("Unique Users by Admission Year:")
        print(f"{'Batch Year':<20} | {'Unique User Count':>20}")
        print("-" * 50)
        for year, count in sorted(metrics['users_by_year'].items()):
            print(f"{year:<20} | {count:>20}")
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

#main function

def main():
    parser = argparse.ArgumentParser(
        description="Analyze a Timetable Generator log file and generate a report.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "filepath",
        help="The path to the log file to be analyzed."
    )
    parser.add_argument(
        "--visualize",
        action="store_true",
        help="Generate and save visualizations as PNG files."
    )
    parser.add_argument(
        "--report",
        nargs='+',
        choices=['usage', 'performance', 'generator', 'users', 'all'],
        help="Specify which report sections to display.\n"
             "Options: usage, performance, generator, all.\n"
             "Can specify multiple, e.g., --report usage performance."
    )
    
    args = parser.parse_args()
    
    parsed_data = parse_log_file(args.filepath)
    
    if not parsed_data:
        print("No data parsed from the log file.")
        return None
        
    metrics = calculate_metrics(parsed_data)
    
    generate_report(metrics, args.report)
    
    if args.visualize:
        create_visualizations(metrics)

if __name__ == "__main__":
    main()