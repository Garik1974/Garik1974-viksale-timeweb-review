#!/usr/bin/python3
import os,sys
print("x-access-token" if "Username" in sys.argv[1] else os.environ["QA7422_GIT_TOKEN"])
