"""Put the repo root on sys.path so tests can import the bot's modules."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
