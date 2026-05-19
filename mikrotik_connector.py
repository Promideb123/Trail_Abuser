"""
MikroTik BRAS Connector
SSH connection to MikroTik routers for bandwidth capping
"""
import paramiko
import time
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class MikroTikConfig:
    """MikroTik SSH configuration per BRAS"""
    ip: str
    username: str
    password: str
    port: int = 22

class MikroTikConnector:
    """Connect to MikroTik router and apply bandwidth caps"""
    
    def __init__(self):
        self.connections: Dict[str, MikroTikConfig] = {}
        self.last_result: str = ""
    
    def add_bras(self, bras_ip: str, username: str, password: str, port: int = 22):
        """Add BRAS connection config"""
        self.connections[bras_ip] = MikroTikConfig(
            ip=bras_ip,
            username=username,
            password=password,
            port=port
        )
    
    def connect(self, bras_ip: str) -> Tuple[bool, str]:
        """Test connection to BRAS"""
        if bras_ip not in self.connections:
            return False, f"BRAS {bras_ip} not configured"
        
        config = self.connections[bras_ip]
        
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(
                config.ip,
                port=config.port,
                username=config.username,
                password=config.password,
                timeout=10
            )
            client.close()
            return True, f"Connected to {bras_ip}"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def apply_bw_cap(self, bras_ip: str, client_id: str, client_ip: str, 
                     original_bw_mbps: int, cap_ratio: float = 0.125) -> Tuple[bool, str]:
        """
        Apply bandwidth cap to client
        cap_ratio: 0.125 = 1/8 = 12.5% of original bandwidth
        Command format:
        /queue simple add comment="Need Investigation" max-limit=15360k/15360k name=<client_id> target=<ip>/32 place-before=0
        """
        if bras_ip not in self.connections:
            return False, f"BRAS {bras_ip} not configured"
        
        config = self.connections[bras_ip]
        
        # Calculate capped bandwidth in kbps
        capped_kbps = int(original_bw_mbps * 1000 * cap_ratio)  # Convert Mbps to kbps, then apply ratio
        
        # Queue name = ClientID
        # Target = IP/32
        # Max-limit = capped_kbps (in k)
        command = (
            f"/queue simple add comment=\"Need Investigation\" "
            f"max-limit={capped_kbps}k/{capped_kbps}k "
            f"name={client_id} target={client_ip}/32 place-before=0"
        )
        
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(
                config.ip,
                port=config.port,
                username=config.username,
                password=config.password,
                timeout=10
            )
            
            # Execute the command
            stdin, stdout, stderr = client.exec_command(command)
            time.sleep(0.5)
            
            # Read output
            output = stdout.read().decode()
            error = stderr.read().decode()
            
            client.close()
            
            if error and 'error' in error.lower():
                return False, f"MikroTik error: {error}"
            
            self.last_result = f"Applied {capped_kbps}k cap to {client_id} ({client_ip})"
            return True, self.last_result
            
        except Exception as e:
            return False, f"Failed to apply cap: {str(e)}"
    
    def remove_bw_cap(self, bras_ip: str, client_ip: str) -> Tuple[bool, str]:
        """Remove bandwidth cap from client"""
        if bras_ip not in self.connections:
            return False, f"BRAS {bras_ip} not configured"
        
        config = self.connections[bras_ip]
        queue_name = f"abuse-cap-{client_ip.replace('.', '-')}"
        
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(
                config.ip,
                port=config.port,
                username=config.username,
                password=config.password,
                timeout=10
            )
            
            cmd = f'/queue simple remove [find name="{queue_name}"]'
            stdin, stdout, stderr = client.exec_command(cmd)
            client.close()
            
            return True, f"Removed cap from {client_ip}"
            
        except Exception as e:
            return False, f"Failed to remove cap: {str(e)}"


# Global instance
mikrotik = MikroTikConnector()