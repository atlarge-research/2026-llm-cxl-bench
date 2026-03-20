#! /bin/bash

MAX_CORE=191

echo "Prefetcher status for all cores:"

enabled_count=0
disabled_count=0

for i in $(seq 0 $MAX_CORE); do
    result=$(rdmsr -p $i 0xc0000108)
    if [[ "$result" -eq '0' ]]; then
        # echo "Core $i: Prefetcher is enabled"
        enabled_count=$((enabled_count+1))
    else
        # echo "Core $i: Prefetcher is disabled"
        disabled_count=$((disabled_count+1))
    fi
done

echo "Enabled cores: $enabled_count"
echo "Disabled cores: $disabled_count"
 
 