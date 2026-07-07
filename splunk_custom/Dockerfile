FROM splunk/splunk:latest

# Switch to root to copy files safely
USER root

# Inject our automation configs directly into the container filesystem
COPY serverclass.conf /opt/splunk/etc/system/local/serverclass.conf
COPY inputs.conf /opt/splunk/etc/system/local/inputs.conf
COPY indexes.conf /opt/splunk/etc/system/local/indexes.conf

# Give Splunk native ownership of these files so the Ansible startup script doesn't freeze
RUN chown splunk:splunk /opt/splunk/etc/system/local/serverclass.conf \
    && chown splunk:splunk /opt/splunk/etc/system/local/inputs.conf \
    && chown splunk:splunk /opt/splunk/etc/system/local/indexes.conf

# Switch back to the default Ansible provisioning user required by the image
USER ansible