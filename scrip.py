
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
