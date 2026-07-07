FROM ubuntu:22.04

# Install core utilities, SSH, FTP, wget, iptables, and ulogd2
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    iproute2 \
    iputils-ping \
    openssh-server \
    vsftpd \
    wget \
    iptables \
    ulogd2 \
    && rm -rf /var/lib/apt/lists/*

# Download and install the Splunk Universal Forwarder
RUN wget -O splunkforwarder.deb "https://download.splunk.com/products/universalforwarder/releases/9.1.2/linux/splunkforwarder-9.1.2-b6b9c8185839-linux-2.6-amd64.deb" \
    && dpkg -i splunkforwarder.deb \
    && rm splunkforwarder.deb

# Set root password and configure standard SSH rules
RUN echo 'root:RootSecurePassword123!' | chpasswd \
    && sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config \
    && sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config \
    && mkdir -p /var/run/sshd

# Copy the admin password seed configuration
COPY system-local/user-seed.conf /opt/splunkforwarder/etc/system/local/user-seed.conf

WORKDIR /app
COPY corporate_loop.py .
COPY entrypoint.sh /entrypoint.sh

# Ensure the script has execution rights
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]