# Infrastructure & Multi-Broker Cluster Setup

## Overview
Setup a self-managed three-node Kafka cluster on your computer across two Ubuntu Server Virtual Machines and an Ubuntu Desktop Host. All three nodes will be communicating over a **VirtualBox Host-only network** using static IP addresses. The VMs will be using NAT as a secondary interface for Internet access.

## Architecture

<p align="center">
  <img src="assets/01-infrastructure.png" alt="infrastructure" width="900">
</p>

## Minimum System Recommended & Softwares

- **Host:** 16 GB RAM, 8 vCPUs, 250 GB disk (SSD for faster read)
- **Each Guest VM:** 2 GB RAM, 2 vCPUs, 25–40 GB disk
- **Ubuntu Desktop** 26.04 LTS
- **Ubuntu Server** 26.04.1 LTS
- **VirtualBox** 7.2.16
- **Java** openjdk-21-jdk
- **kafka** 4.3.1

**Note:** TRY NOT TO RUN OTHER APPLICATIONS WHILE RUNNING THIS LAB AS IT WOULD RESULT TO HEAVY USE OF THE SYSTEM RAM AND DISK I/O.

## Step-by-Step Guide

### 1. Create the Host-only Network in VirtualBox

On the Ubuntu host, open:

**VirtualBox → File → Tools → Network**

Create `vboxnet0` if it does not already exist.

Configure the adapter manually:

- IPv4 Address: `192.168.56.1`
- IPv4 Network Mask: `255.255.255.0`
- DHCP Server: **Disabled**

I am using a static address so that Kafka broker addresses remain predictable.

---
### 2. Create the Two Ubuntu Server VMs

Download **Ubuntu Server 26.04.1 LTS** from the official Ubuntu website. [https://ubuntu.com/download/server]

**Create `kafka-1`**

1. Select **New** in VirtualBox.
2. Name the VM `kafka-1`.
3. Select the VM storage location.
4. Attach the Ubuntu Server 26.04.1 LTS ISO.
5. Select OS:Linux → OS Distribution: Ubuntu → OS Version: Ubuntu (64-bit).
6. During installation:
   - Create the required user account.
   - Allocate **2 GB RAM**.
   - Allocate **25–40 GB** dynamically allocated VDI storage.
7. After installation, shutdown and configure those in VirtualBox settings for the Guest OS:
    - System
        - Processor: **2 CPUs**
    - Network
        - Adapter 1: **NAT**
        - Adapter 2: **Host-only Adapter**
        - Host-only network: `vboxnet0`

The NAT interface provides Internet access for package installation and updates. The Host-only interface provides the private Kafka cluster network.

**Create `kafka-2`**

After `kafka-1` has been installed and shut down cleanly:

1. Right-click `kafka-1` → **Clone**.
2. Name the clone `kafka-2`.
3. Select **Full clone**.
4. Click finish.

The second VM should then receive its own network identity.

---

### 3. Network Configuration

Now that we have a Host machine and two working Guest Virtual Machines, we need to configure the three on the same network so that they can see each other.

Start Kafka-1, login and edit the Netplan configuration:

```bash
sudo nano /etc/netplan/00-installer-config.yaml
```

Add the static Ip address 192.168.56.101/24 to the Host-only interface `enp0s8`. Your configuration file should look like this:

```yaml
network:
  version: 2
  ethernets:
    enp0s3:                    # NAT interface
      dhcp4: true
      dhcp6: true
    enp0s8:                    # Host-only interface
      dhcp4: false
      addresses:
        - 192.168.56.101/24
```

save the file and apply the configuration:

```bash
sudo netplan apply
```
 
 Verify that the configuration works:

 ```bash
ip a
```

You should get a similar output:

<p align="center">
  <img src="assets/01-netplan.png" alt="infrastructure" width="900">
</p>

Repeat the same process for the second VM kafka-2 but use this ip address:

```text
192.168.56.102/24
```
 
 Test the connectivity to the two ip addresses from the Host Terminal:

```bash
ping 192.168.56.101
ping 192.168.56.102
```

On the Ubuntu Host, we need to allow the kafka brokers and controller traffic over the Host-only network:

```bash
sudo ufw allow from 192.168.56.0/24 to any port 9092
sudo ufw allow from 192.168.56.0/24 to any port 9093
```

We want the firewall to restrict Port 9092 for kafka broker traffic and Port 9093 kRaft Controllaer traffic to the private Host-only network.

**Optional:** We can configure SSH Access to the two VMs. SSH provides a much more practical administration interface than relying on VirtualBox clipboard.

Make sure both VMs are powered on and connected following the setup so far.

On each VM:

```bash
sudo apt update
sudo apt install -y openssh-server
sudo systemctl enable --now ssh
```

From the host, generate an Ed25519 key if one is not already available:

```bash
ssh-keygen -t ed25519
```

Accept the default key location.

Copy the key to both VMs:

```bash
ssh-copy-id vboxuser@192.168.56.101
ssh-copy-id vboxuser@192.168.56.102
```

Replace `vboxuser` with the actual VM username.

Open a Terminal tab for each vm and Test:

```bash
ssh vboxuser@192.168.56.101
ssh vboxuser@192.168.56.102
```

### 4. Install Java and kafka 

We need to first make sure Java is running on all nodes before we install kafka.

On **all three nodes**:

```bash
sudo apt update
sudo apt install -y openjdk-21-jdk
java -version
```

Verify that Java 21 is available before proceeding.

On every node:

```bash
cd /opt
sudo wget https://downloads.apache.org/kafka/4.3.1/kafka_2.13-4.3.1.tgz
sudo tar -xzf kafka_2.13-4.3.1.tgz
sudo mv kafka_2.13-4.3.1 kafka
sudo rm kafka_2.13-4.3.1.tgz
sudo chown -R $USER:$USER /opt/kafka
```

Create the Kafka data directory:

```bash
sudo mkdir -p /var/lib/kafka/data
sudo chown -R $USER:$USER /var/lib/kafka
```
**Configure KRaft on All Three Nodes**

On every node:

Back up the configuration:

```bash
cp /opt/kafka/config/server.properties \
   /opt/kafka/config/server.properties.bak
```

Edit:

```bash
nano /opt/kafka/config/server.properties
```

The following configuration should be common on all three nodes except the specific node configuration noted in the code comment, leave other values at their default:

```properties
############################# Server Basics #############################

process.roles=broker,controller #Combined mode is not recommended in critical deployment environments.

node.id=1 #Change this for each node with Host as node 3 and kafka-2 as 2

controller.quorum.voters=1@192.168.56.101:9093,2@192.168.56.102:9093,3@192.168.56.1:9093


############################# Socket Server Settings #############################

listeners=PLAINTEXT://:9092,CONTROLLER://:9093

inter.broker.listener.name=PLAINTEXT

advertised.listeners=PLAINTEXT://192.168.56.101:9092 #change to each node static ip address host is 192.168.56.1:9092 and kafka-2 is 192.168.56.102:9092

controller.listener.names=CONTROLLER

listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT

############################# Log Basics #############################

log.dirs=/var/lib/kafka/data

```

Why `advertised.listeners` Matters

Clients initially connect to a bootstrap server, but Kafka subsequently returns broker metadata to those clients. The advertised broker address therefore needs to be reachable from the client's network.

For this hybrid architecture, the Host-only addresses are therefore used as the advertised broker addresses.

### 5. Starting kafka Cluster

Generate a Kafka cluster ID from the host:

```bash
/opt/kafka/bin/kafka-storage.sh random-uuid
```

Save the returned UUID.

Use the **same cluster ID on all three nodes**.

You should have four terminal windows opened on your Ubuntu Host system. SSH into each VMs and keep it running. Use the third to run kafka on the host and the fourth to communicate with the cluster.

On every node run (Replace `<CLUSTER_ID>` with the generated UUID.):

```bash
/opt/kafka/bin/kafka-storage.sh format \
  -t <CLUSTER_ID> \
  -c /opt/kafka/config/server.properties
```

Your terminal should output something like this:

```bash
Bootstrap metadata: BootstrapMetadata(records=[ApiMessageAndVersion(FeatureLevelRecord(name='metadata.version', featureLevel=30) at version 0), ApiMessageAndVersion(FeatureLevelRecord(name='eligible.leader.replicas.version', featureLevel=1) at version 0), ApiMessageAndVersion(FeatureLevelRecord(name='group.version', featureLevel=1) at version 0), ApiMessageAndVersion(FeatureLevelRecord(name='share.version', featureLevel=1) at version 0), ApiMessageAndVersion(FeatureLevelRecord(name='streams.version', featureLevel=1) at version 0), ApiMessageAndVersion(FeatureLevelRecord(name='transaction.version', featureLevel=2) at version 0)], metadataVersionLevel=30, source=format command)
Formatting metadata directory /var/lib/kafka/data with metadata.version 4.3-IV0.
```

Start Kafka on each node (First start with node-1 kafka-1):

```bash
/opt/kafka/bin/kafka-server-start.sh \
  /opt/kafka/config/server.properties
```

**Verify the cluster**

From the fourth terminal on the host, query the broker APIs:

```bash
/opt/kafka/bin/kafka-broker-api-versions.sh \
  --bootstrap-server \
  192.168.56.101:9092,192.168.56.102:9092,192.168.56.1:9092
```

Successful responses from the brokers provide an initial indication that the cluster is reachable.

Now we have a running three-node self-managed kafka cluster in kRaft mode.

### GREAT WORK!

## References

1. **Apache Kafka Documentation — KRaft**  
   https://kafka.apache.org/documentation/#kraft

2. **Apache Kafka — Quick Start**  
   https://kafka.apache.org/quickstart

3. **Apache Kafka — Broker Configurations**  
   https://kafka.apache.org/documentation/#brokerconfigs

4. **VirtualBox — Host-only Networking**  
   https://www.virtualbox.org/manual/ch06.html#network_hostonly

5. **Netplan Documentation**  
   https://netplan.readthedocs.io/en/stable/netplan-tutorial/

6. **Ubuntu Server — OpenSSH Server**  
   https://ubuntu.com/server/docs/openssh-server