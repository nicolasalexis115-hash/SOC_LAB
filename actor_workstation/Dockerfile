FROM alpine:latest

RUN apk add --no-cache bash nmap netcat-openbsd openssh-client sshpass dos2unix

WORKDIR /app
COPY actor_script.sh /app/actor_script.sh
RUN dos2unix /app/actor_script.sh && chmod +x /app/actor_script.sh

# Change this from ENTRYPOINT to CMD
CMD ["/app/actor_script.sh"]