# jsonl-tokstat

Streaming `.jsonl` conversation trace profiler that computes p50/p95/max token distributions, flags malformed JSON lines, and estimates xAI `grok-4.7` API costs with vs. without prefix caching.

## Usage
```bash
python3 tokstat.py traces.jsonl
```

## License
MIT
