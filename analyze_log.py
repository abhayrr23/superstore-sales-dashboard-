"""
Optional: analyse a serial log saved from the Arduino Serial Monitor.
Save the output as lid_log.csv (header: millis,distance_cm,state), then run:
    python analyze_log.py lid_log.csv
"""
import sys
import pandas as pd

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "lid_log.csv")
df["seconds"] = (df["millis"] - df["millis"].iloc[0]) / 1000
opens = ((df["state"] == "OPEN") & (df["state"].shift() == "CLOSED")).sum()
open_time = (df["state"] == "OPEN").mean() * df["seconds"].iloc[-1]
print(f"Log duration     : {df['seconds'].iloc[-1]:.0f} s")
print(f"Times lid opened : {opens}")
print(f"Total open time  : {open_time:.0f} s")
print(f"Avg open time    : {open_time / max(opens, 1):.1f} s per use")
print(f"Min distance seen: {df['distance_cm'].min()} cm")
