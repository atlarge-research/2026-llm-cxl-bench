#! /bin/bash

MAX_CORE=191

for i in $(seq 0 $MAX_CORE); do
    wrmsr -p $i 0xc0000108 1c
done