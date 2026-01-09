import psutil
import subprocess
import platform
import json
from typing import Dict, Any, Optional

class HardwareResourceChecker:
    def __init__(self):
        self.resources = {}
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get basic system information"""
        return {
            'os': platform.system(),
            'os_version': platform.release(),
            'architecture': platform.architecture()[0],
            'cpu_count': psutil.cpu_count(),
            'cpu_percent': psutil.cpu_percent(interval=1),
            'ram_total': psutil.virtual_memory().total,
            'ram_available': psutil.virtual_memory().available,
            'ram_used': psutil.virtual_memory().used,
            'ram_percent': psutil.virtual_memory().percent
        }
    
    def get_nvidia_gpu_info(self) -> Optional[Dict[str, Any]]:
        """Get NVIDIA GPU information"""
        try:
            # Query multiple GPU metrics
            result = subprocess.run([
                'nvidia-smi', 
                '--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,utilization.memory',
                '--format=csv,noheader,nounits'
            ], capture_output=True, text=True, check=True)
            
            gpu_info = result.stdout.strip().split(',')
            return {
                'vendor': 'NVIDIA',
                'name': gpu_info[0],
                'memory_total': int(gpu_info[1]),
                'memory_used': int(gpu_info[2]),
                'memory_free': int(gpu_info[3]),
                'gpu_utilization': int(gpu_info[4]),
                'memory_utilization': int(gpu_info[5])
            }
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
    
    def get_amd_gpu_info(self) -> Optional[Dict[str, Any]]:
        """Get AMD GPU information"""
        try:
            # Try ROCm info
            result = subprocess.run(['rocminfo'], capture_output=True, text=True, check=True)
            # Parse ROCm output (simplified)
            return {
                'vendor': 'AMD',
                'type': 'ROCm',
                'info': result.stdout[:500]  # First 500 chars
            }
        except (subprocess.CalledProcessError, FileNotFoundError):
            try:
                # Try AMD GPU info via wmi (Windows)
                import wmi
                c = wmi.WMI()
                for gpu in c.Win32_VideoController():
                    if 'AMD' in gpu.Name or 'Radeon' in gpu.Name:
                        return {
                            'vendor': 'AMD',
                            'name': gpu.Name,
                            'memory': gpu.AdapterRAM / (1024**3)
                        }
            except ImportError:
                pass
            return None
    
    def get_intel_gpu_info(self) -> Optional[Dict[str, Any]]:
        """Get Intel GPU information"""
        try:
            # Try Intel GPU info via wmi (Windows)
            import wmi
            c = wmi.WMI()
            for gpu in c.Win32_VideoController():
                if 'Intel' in gpu.Name or 'Iris' in gpu.Name:
                    return {
                        'vendor': 'Intel',
                        'name': gpu.Name,
                        'memory': gpu.AdapterRAM / (1024**3)
                    }
        except ImportError:
            pass
        return None
    
    def get_openvino_info(self) -> Optional[Dict[str, Any]]:
        """Get OpenVINO device information"""
        try:
            # Check if OpenVINO is available
            import openvino
            # This would require specific OpenVINO API calls
            return {
                'vendor': 'Intel',
                'type': 'OpenVINO',
                'available_devices': ['CPU', 'GPU', 'VPU']  # Example devices
            }
        except ImportError:
            return None
    
    def get_cuda_info(self) -> Optional[Dict[str, Any]]:
        """Get CUDA information"""
        try:
            result = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], 
                                   capture_output=True, text=True, check=True)
            return {
                'vendor': 'NVIDIA',
                'type': 'CUDA',
                'gpu_name': result.stdout.strip()
            }
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
    
    def get_vulkan_info(self) -> Optional[Dict[str, Any]]:
        """Get Vulkan information"""
        try:
            # Try to get Vulkan info via vulkaninfo
            result = subprocess.run(['vulkaninfo'], capture_output=True, text=True, check=True)
            return {
                'vendor': 'Vulkan',
                'type': 'Vulkan',
                'info': result.stdout[:500]  # First 500 chars
            }
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
    
    def get_cpu_info(self) -> Dict[str, Any]:
        """Get detailed CPU information"""
        try:
            import cpuinfo
            info = cpuinfo.get_cpu_info()
            return {
                'vendor': info['brand_raw'],
                'arch': info['arch'],
                'bits': info['bits'],
                'count': psutil.cpu_count(),
                'frequency': psutil.cpu_freq().current if psutil.cpu_freq() else None
            }
        except ImportError:
            # Fallback to basic info
            return {
                'vendor': platform.processor(),
                'arch': platform.architecture()[0],
                'bits': platform.architecture()[0],
                'count': psutil.cpu_count()
            }
    
    def get_all_resources(self) -> Dict[str, Any]:
        """Get all available resources across different hardware vendors"""
        self.resources = {}
        
        # System info
        self.resources['system'] = self.get_system_info()
        
        # CPU info
        self.resources['cpu'] = self.get_cpu_info()
        
        # GPU info (try multiple vendors)
        gpu_info = []
        
        # NVIDIA GPUs
        nvidia_gpu = self.get_nvidia_gpu_info()
        if nvidia_gpu:
            gpu_info.append(nvidia_gpu)
        
        # AMD GPUs
        amd_gpu = self.get_amd_gpu_info()
        if amd_gpu:
            gpu_info.append(amd_gpu)
        
        # Intel GPUs
        intel_gpu = self.get_intel_gpu_info()
        if intel_gpu:
            gpu_info.append(intel_gpu)
        
        if gpu_info:
            self.resources['gpus'] = gpu_info
        
        # Accelerator info (CUDA, Vulkan, etc.)
        accelerator_info = []
        
        cuda_info = self.get_cuda_info()
        if cuda_info:
            accelerator_info.append(cuda_info)
        
        vulkan_info = self.get_vulkan_info()
        if vulkan_info:
            accelerator_info.append(vulkan_info)
        
        openvino_info = self.get_openvino_info()
        if openvino_info:
            accelerator_info.append(openvino_info)
        
        if accelerator_info:
            self.resources['accelerators'] = accelerator_info
        
        return self.resources
    
    def format_resources(self) -> str:
        """Format resources for display"""
        output = "=== System Resources ===\n"
        output += f"OS: {self.resources['system']['os']} {self.resources['system']['os_version']}\n"
        output += f"CPU: {self.resources['cpu']['vendor']}\n"
        output += f"RAM: {self.resources['system']['ram_total'] / (1024**3):.2f} GB\n"
        
        if 'gpus' in self.resources:
            output += "\n=== GPUs ===\n"
            for gpu in self.resources['gpus']:
                output += f"Vendor: {gpu['vendor']}\n"
                if 'name' in gpu:
                    output += f"Name: {gpu['name']}\n"
                if 'memory_total' in gpu:
                    output += f"VRAM: {gpu['memory_total']} MB\n"
                if 'memory_used' in gpu:
                    output += f"Used VRAM: {gpu['memory_used']} MB\n"
        
        if 'accelerators' in self.resources:
            output += "\n=== Accelerators ===\n"
            for accel in self.resources['accelerators']:
                output += f"Type: {accel['type']}\n"
                output += f"Vendor: {accel['vendor']}\n"
        
        return output

    def get_optimal_workers(self) -> int:
        """
        Calculate optimal number of parallel workers based on system resources

        Returns:
            Optimal worker count (integer)
        """

        # Base on CPU cores
        cpu_count = self.resources.get('system', {}).get('cpu_count', 1)

        # Start with half of CPU cores, minimum 1
        optimal = max(1, cpu_count // 2)

        # Check RAM availability (in GB)
        ram_total_gb = self.resources.get('system', {}).get('ram_total', 0) / (1024**3)
        if ram_total_gb < 2:
            optimal = min(optimal, 1)  # Very low RAM - use only 1 worker
        elif ram_total_gb < 4:
            optimal = min(optimal, 2)
        elif ram_total_gb < 8:
            optimal = min(optimal, 3)

        # Check for NVIDIA GPU with VRAM >= 4GB
        if 'gpus' in self.resources:
            for gpu in self.resources['gpus']:
                if gpu.get('vendor') == 'NVIDIA':
                    memory_total_mb = gpu.get('memory_total', 0)
                    if memory_total_mb >= 4096:  # 4GB+ VRAM
                        optimal = min(optimal + 2, 8)  # Add 2 workers if GPU is available and capable
                        break

        # Check for AMD ROCm or Intel OpenVINO (can also accelerate)
        if 'accelerators' in self.resources:
            for accel in self.resources['accelerators']:
                if accel.get('type') in ['ROCm', 'OpenVINO']:
                    optimal = min(optimal + 1, 8)  # Add 1 worker
                    break

        # Cap at reasonable maximum (avoid overloading system)
        optimal = min(optimal, 16)

        return optimal

# Usage example
def main():
    checker = HardwareResourceChecker()
    
    # Get all resources
    resources = checker.get_all_resources()
    
    # Print formatted output
    print(checker.format_resources())
    
    # Or get raw data for your app
    print("\nRaw JSON:")
    print(json.dumps(resources, indent=2))

if __name__ == "__main__":
    main()
