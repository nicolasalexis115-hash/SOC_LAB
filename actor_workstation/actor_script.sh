#!/bin/bash

echo "[*] Actor Workstation Online. Targeting $TARGET_IP"
echo "[*] Assigned Mode: $ACTOR_MODE"

# Give the target a few seconds to fully boot
sleep 30 

if [ "$ACTOR_MODE" == "NORMAL" ]; then
    echo "[-] Executing Normal User Behavior..."
    
    # Random 1-port check (50% chance to run)
    if [ $((RANDOM % 2)) -eq 0 ]; then
        RND_PORT=$((RANDOM % 1000 + 80))
        echo "[-] Checking random port: $RND_PORT"
        nc -z -w 2 $TARGET_IP $RND_PORT
    fi
    
    # Successful SSH Login
    echo "[-] Logging into SSH as $TARGET_USER..."
    sshpass -p "$TARGET_PASS" ssh -o StrictHostKeyChecking=no $TARGET_USER@$TARGET_IP "exit"
    echo "[-] Normal operations complete. Going to sleep."

elif [ "$ACTOR_MODE" == "THREAT" ]; then
    echo "[!] Executing Threat Actor Behavior..."
    
    # Nmap port scan (100 sequential ports from a random starting point)
    START_PORT=$((RANDOM % 5000 + 1))
    END_PORT=$((START_PORT + 100))
    echo "[!] Initiating NMAP scan on ports $START_PORT-$END_PORT..."
    nmap -p $START_PORT-$END_PORT $TARGET_IP
    
    # 10 Failed SSH Logins (Multiple SSH Logins Attempts)
    USERS=("root" "admin" "test" "guest" "support")
    PASSWORDS=("123456" "password" "root" "toor" "admin123")
    
    echo "[!] Initiating Multiple SSH Logins Attempts ..."
    for i in {1..10}; do
        RND_USER=${USERS[$RANDOM % ${#USERS[@]}]}
        RND_PASS=${PASSWORDS[$RANDOM % ${#PASSWORDS[@]}]}
        echo "    Trying $RND_USER:$RND_PASS..."
        # It will fail by design
        sshpass -p "$RND_PASS" ssh -o StrictHostKeyChecking=no $RND_USER@$TARGET_IP "exit" 2>/dev/null
        sleep 1
    done

    # Run a second scan later in the cycle to ensure events are generated after UF/app deployment settles
    echo "[!] Running follow-up NMAP scan on common ports..."
    nmap -sT -Pn -p 1-1024 $TARGET_IP

    echo "[!] Threat operations complete. Going to sleep."
fi

# Keep container alive until the Orchestrator kills it
sleep 3600