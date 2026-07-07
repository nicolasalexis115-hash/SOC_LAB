#!/bin/bash

# --- DYNAMIC IDENTITY INJECTION ---
# Grab the variables passed by the Orchestrator, or fallback to defaults
NEW_USER=${TARGET_USER:-"sysadmin"}
NEW_HOST=${TARGET_HOSTNAME:-"DESKTOP-DEFAULT"}

# 1. Apply the new Hostname and User
hostname $NEW_HOST
echo "127.0.0.1 $NEW_HOST" >> /etc/hosts
useradd -m -s /bin/bash $NEW_USER
echo "$NEW_USER:password123" | chpasswd

# --- STANDARD SYSTEM PREP ---
mkdir -p /var/run/sshd /var/log/ulog/
touch /var/log/auth.log
chmod 644 /var/log/auth.log
chmod -R 755 /var/log/ulog/

ssh-keygen -A
sed -i 's@session\s*required\s*pam_loginuid.so@session optional pam_loginuid.so@g' /etc/pam.d/sshd

service ulogd2 start
/usr/sbin/sshd -D -E /var/log/auth.log &

iptables -A INPUT -j NFLOG --nflog-group 0

# --- SPLUNK CONFIGURATION ---
su - splunkfwd -c "/opt/splunkforwarder/bin/splunk start --accept-license --answer-yes --no-prompt"
su - splunkfwd -c "/opt/splunkforwarder/bin/splunk set deploy-poll 192.168.10.10:8089 -auth admin:MySplunkForwarderPass123!"

# Force Splunk to use the dynamically generated hostname for all logs!
su - splunkfwd -c "/opt/splunkforwarder/bin/splunk set servername $NEW_HOST -auth admin:MySplunkForwarderPass123!"
su - splunkfwd -c "/opt/splunkforwarder/bin/splunk restart"

# --- MAIN LOOP ---
exec python3 -u /app/corporate_loop.py