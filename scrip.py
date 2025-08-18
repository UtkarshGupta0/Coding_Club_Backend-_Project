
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