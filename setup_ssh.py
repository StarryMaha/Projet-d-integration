import paramiko
import os

host = "192.168.59.3"
username = "mininet"
password = "mininet"
key_path = os.path.expanduser("~/.ssh/id_rsa.pub")

if not os.path.exists(key_path):
    print("Generating SSH key...")
    os.system(f'ssh-keygen -t rsa -b 2048 -f {os.path.expanduser("~/.ssh/id_rsa")} -N "" -q')

with open(key_path) as f:
    pubkey = f.read().strip()

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, username=username, password=password)

stdin, stdout, stderr = ssh.exec_command("mkdir -p ~/.ssh && chmod 700 ~/.ssh")
stdin, stdout, stderr = ssh.exec_command(f'echo "{pubkey}" >> ~/.ssh/authorized_keys')
stdin, stdout, stderr = ssh.exec_command("chmod 600 ~/.ssh/authorized_keys")
exit_status = stdout.channel.recv_exit_status()

if exit_status == 0:
    print("SSH key copied successfully! Testing passwordless login...")
    os.system(f'ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null {username}@{host} "echo PASSWORD-LESS-SSH-OK"')
else:
    print(f"Failed with exit status {exit_status}")
    print(stderr.read().decode())

ssh.close()
