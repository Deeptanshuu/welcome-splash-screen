#!/usr/bin/env python3

import socket
import subprocess
import re
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.columns import Columns
from rich.box import SIMPLE_HEAD

def get_public_ip():
    try:
        result = subprocess.run(['curl', '-s', 'https://ifconfig.me'], 
                              capture_output=True, text=True, timeout=3)
        return result.stdout.strip()
    except:
        return "N/A"

def get_local_ip():
    try:
        result = subprocess.run(['hostname', '-I'], 
                              capture_output=True, text=True)
        return result.stdout.strip().split()[0]
    except:
        return "N/A"

def parse_gpu_info():
    try:
        result = subprocess.run(['gpustat', '-a'], capture_output=True, text=True)
        output = result.stdout.strip()
        
        if not output:
            return None, []
        
        lines = output.split('\n')
        
        # Extract driver version from first line
        driver_version = None
        for line in lines:
            if 'NVIDIA' in line or any(char.isdigit() for char in line.split()[-1]):
                version_match = re.search(r'(\d+\.\d+\.\d+)', line)
                if version_match:
                    driver_version = version_match.group(1)
                break
        
        # Extract GPU information
        gpus = []
        for line in lines:
            if line.strip().startswith('['):
                gpu_match = re.match(r'\[(\d+)\]\s+([^|]+)\|\s*([^,]+),\s*([^,]+),\s*([^(]+)\([^)]+\),\s*([^|]+)\|\s*([^|]+)\|', line)
                if gpu_match:
                    gpu_id = gpu_match.group(1)
                    gpu_name = gpu_match.group(2).strip()
                    temp = gpu_match.group(3).strip()
                    fan = gpu_match.group(4).strip()
                    util = gpu_match.group(5).strip()
                    power = gpu_match.group(6).strip()
                    memory = gpu_match.group(7).strip()
                    
                    gpus.append({
                        'id': gpu_id,
                        'name': gpu_name,
                        'temp': temp,
                        'fan': fan,
                        'util': util,
                        'power': power,
                        'memory': memory
                    })
        
        return driver_version, gpus
    
    except Exception as e:
        return None, []

def create_gpu_panel():
    driver_version, gpus = parse_gpu_info()
    
    if not gpus:
        return Panel("[red]No GPU information available[/red]", title="[bold green]GPU Status[/bold green]", border_style="green")
    
    # Create GPU table
    table = Table(show_header=True, header_style="bold cyan", box=SIMPLE_HEAD, padding=(0,1), style="dim")
    table.add_column("GPU", style="bold green")
    table.add_column("Model", style="green")
    table.add_column("Temp", style="bold yellow")
    table.add_column("Fan", style="blue")
    table.add_column("Util", style="magenta")
    table.add_column("Power", style="red")
    table.add_column("Memory", style="cyan")
    
    for gpu in gpus:
        table.add_row(
            gpu['id'],
            gpu['name'],
            gpu['temp'],
            gpu['fan'],
            gpu['util'],
            gpu['power'],
            gpu['memory']
        )
    
    title = f"[bold green]GPU Status"
    if driver_version:
        title += f" (Driver: {driver_version})"
    title += "[/bold green]"
    
    return Panel(
        table,
        title=title,
        title_align="center",
        border_style="green",
        padding=(1, 2)
    )

def create_network_panel():
    # Create network info table
    table = Table(show_header=False, box=None,)
    table.add_column(style="cyan bold")
    table.add_column(style="white")
    
    hostname = socket.gethostname()
    local_ip = get_local_ip()
    public_ip = get_public_ip()
    current_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
    
    table.add_row("Host:", hostname)
    table.add_row("Local IP:", local_ip)
    table.add_row("Public IP:", public_ip)
    table.add_row("Time:", current_time)
    
    return Panel(
        table,
        title="[bold green] Network[/bold green]",
        title_align="center",
        border_style="green",
        padding=(2, 6)
    )

def create_cpu_panel():
    # Create CPU info table
    table = Table(show_header=False, box=None)
    table.add_column(style="cyan bold")
    table.add_column(style="white")

    cpu_data = {}
    try:
        result = subprocess.run(['lscpu', '-J'], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            import json
            obj = json.loads(result.stdout)
            for item in obj.get('lscpu', []):
                key = (item.get('field', '') or '').strip(':')
                value = (item.get('data', '') or '').strip()
                if key:
                    cpu_data[key] = value
        else:
            fallback = subprocess.run(['lscpu'], capture_output=True, text=True)
            for line in fallback.stdout.splitlines():
                if ':' in line:
                    k, v = line.split(':', 1)
                    cpu_data[k.strip()] = v.strip()
    except Exception:
        pass

    model_name = cpu_data.get('Model name') or cpu_data.get('Model') or 'N/A'
    architecture = cpu_data.get('Architecture') or 'N/A'
    cpu_count = cpu_data.get('CPU(s)') or 'N/A'
    cores_per_socket = cpu_data.get('Core(s) per socket') or 'N/A'

    table.add_row("CPU:", model_name)
    table.add_row("Architecture:", architecture)
    table.add_row("CPU(s):", cpu_count)
    table.add_row("Core(s) per socket:", cores_per_socket)

    return Panel(
        table,
        title="[bold green] CPU Status[/bold green]",
        title_align="center",
        border_style="green",
        padding=(2, 6)
    )

def create_disk_panel():
    # Create disk info table
    table = Table(
        show_header=True,
        header_style="bold cyan",
        box=SIMPLE_HEAD,
        padding=(0,1),
        style="dim"
    )
    table.add_column("Mount", style="cyan", overflow="fold")
    table.add_column("Size", style="white", justify="right")
    table.add_column("Used", style="magenta", justify="right")
    table.add_column("Free", style="green", justify="right")
    table.add_column("Use%", style="red", justify="right")
    
    try:
        df_proc = subprocess.run(
            ['df', '-h', '-x', 'tmpfs', '-x', 'devtmpfs', '-x', 'squashfs'],
            capture_output=True,
            text=True
        )
        lines = [line for line in df_proc.stdout.splitlines() if line.strip()]
        # Skip header
        for line in lines[1:]:
            parts = line.split()
            if len(parts) < 6:
                continue
            filesystem, size, used, avail, usep, mount = parts[0], parts[1], parts[2], parts[3], parts[4], parts[-1]
            # Keep primary mounts; skip pseudofs and very long device names mounted in /snap
            if mount.startswith('/snap'):
                continue
            table.add_row(mount, size, used, avail, usep)
    except Exception:
        table.add_row("/", "N/A", "N/A", "N/A", "N/A")
    
    return Panel(
        table,
        title="[bold green] Disk Status[/bold green]",
        title_align="center",
        border_style="green",
        padding=(1, 18)
    )
    

def create_memory_panel():
    # Create memory info table
    table = Table(
        show_header=True,
        header_style="bold cyan",
        box=SIMPLE_HEAD,
        padding=(0,1),
        style="dim"
    )
    table.add_column("Type", style="cyan")
    table.add_column("Total", style="white", justify="right")
    table.add_column("Used", style="magenta", justify="right")
    table.add_column("Free", style="green", justify="right")
    table.add_column("Avail", style="yellow", justify="right")
    
    mem_row = ("N/A", "N/A", "N/A", "N/A")
    swap_row = ("N/A", "N/A", "N/A")
    try:
        free_proc = subprocess.run(['free', '-h'], capture_output=True, text=True)
        lines = [line for line in free_proc.stdout.splitlines() if line.strip()]
        for line in lines:
            parts = line.split()
            if line.lower().startswith('mem:') and len(parts) >= 7:
                # Mem: total used free shared buff/cache available
                _, total, used, free, _, _, avail = parts[:7]
                mem_row = (total, used, free, avail)
            elif line.lower().startswith('swap:') and len(parts) >= 4:
                _, total, used, free = parts[:4]
                swap_row = (total, used, free)
    except Exception:
        pass
    
    table.add_row("Mem", *mem_row)
    table.add_row("Swap", swap_row[0], swap_row[1], swap_row[2], "-")
    table.add_row()
    
    return Panel(
        table,
        title="[bold green] Memory Status[/bold green]",
        title_align="center",
        border_style="green",
        padding=(1, 6)
    )
    
def create_process_panel():
    # Create process info table
    table = Table(
        show_header=True,
        header_style="bold cyan",
        box=SIMPLE_HEAD,
        padding=(0,1),
        style="dim"
    )
    table.add_column("PID", style="cyan", justify="right")
    table.add_column("User", style="white")
    table.add_column("CPU%", style="magenta", justify="right")
    table.add_column("MEM%", style="yellow", justify="right")
    table.add_column("Command", style="green", overflow="fold")
    
    try:
        proc = subprocess.run(
            ['ps', '-eo', 'pid,user,pcpu,pmem,comm', '--sort=-pcpu,-pmem'],
            capture_output=True,
            text=True
        )
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        # Skip header and take top 4
        for line in lines[1:4]:
            parts = line.split(None, 4)
            if len(parts) < 5:
                continue
            pid, user, pcpu, pmem, comm = parts
            table.add_row(pid, user, pcpu, pmem, comm)
    except Exception:
        table.add_row("-", "-", "-", "-", "N/A")
    
    return Panel(
        table,
        title="[bold green] Top Processes[/bold green]",
        title_align="center",
        border_style="green",
        padding=(1, 14)
    )

def main():
    console = Console()
    
    # Create welcome message
    welcome_msg = '''
██╗    ██╗███████╗██╗      ██████╗ ██████╗ ███╗   ███╗███████╗    ██████╗ ███████╗███████╗██████╗ ████████╗ █████╗ ███╗   ██╗███████╗██╗  ██╗██╗   ██║
██║    ██║██╔════╝██║     ██╔════╝██╔═══██╗████╗ ████║██╔════╝    ██╔══██╗██╔════╝██╔════╝██╔══██╗╚══██╔══╝██╔══██╗████╗  ██║██╔════╝██║  ██║██║   ██║
██║ █╗ ██║█████╗  ██║     ██║     ██║   ██║██╔████╔██║█████╗      ██║  ██║█████╗  █████╗  ██████╔╝   ██║   ███████║██╔██╗ ██║███████╗███████║██║   ██║
██║███╗██║██╔══╝  ██║     ██║     ██║   ██║██║╚██╔╝██║██╔══╝      ██║  ██║██╔══╝  ██╔══╝  ██╔═══╝    ██║   ██╔══██║██║╚██╗██║╚════██║██╔══██║██║   ██║
╚███╔███╔╝███████╗███████╗╚██████╗╚██████╔╝██║ ╚═╝ ██║███████╗    ██████╔╝███████╗███████╗██║        ██║   ██║  ██║██║ ╚████║███████║██║  ██║╚██████╔╝
 ╚══╝╚══╝ ╚══════╝╚══════╝ ╚═════╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝    ╚═════╝ ╚══════╝╚══════╝╚═╝        ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ 
'''
    
    welcome_panel = Panel(
        welcome_msg, 
        title="[bold green]Custodian of Family value - P. Griffin[/bold green]",
        title_align="center",
        border_style="green",
        style="bold green",
        padding=(1,25),
    )
    
    # Create GPU and Network panels
    gpu_panel = create_gpu_panel()
    network_panel = create_network_panel()
    cpu_panel = create_cpu_panel()
    disk_panel = create_disk_panel()
    memory_panel = create_memory_panel()
    process_panel = create_process_panel()
    
    # Create side-by-side layout
    column1 = Columns(
        [gpu_panel, network_panel, cpu_panel], 
        align="center",
    )
    
    column2 = Columns(
        [disk_panel, memory_panel, process_panel],
        align="center",
        padding=(0, 1)
    )
    
    
    console.print()
    console.print(welcome_panel)
    console.print()
    console.print(column1)
    console.print()
    console.print(column2)
    console.print()

if __name__ == "__main__":
    main()