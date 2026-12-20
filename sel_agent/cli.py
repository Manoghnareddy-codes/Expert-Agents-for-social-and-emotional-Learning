"""Ask from the terminal: python -m sel_agent.cli "Empathy activities for ages 9-12" --class C2"""
import argparse

from .workflow import ask

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--class", dest="class_id")
    a = p.parse_args()
    r = ask(a.question, a.class_id)
    print(r["answer"], "\n\n--- how I got this ---")
    for t in r["trace"]:
        print(f"{t['agent']:<18} {t['ms']:>7} ms  {t['note']}")
