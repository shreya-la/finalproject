# 3. SYSTEM SPECIFICATION

## 3.1 Hardware Requirements

The system is implemented entirely in software and runs on an ordinary laptop or desktop computer. No quantum hardware is required, because the quantum algorithm is executed on a simulator. The amount of memory determines the largest problem the quantum simulator can handle: simulating n qubits requires storing 2^n complex numbers, so 20 qubits need about 16 MB and are well within the capacity of any modern machine.

TABLE: Table S3.1: Hardware requirements
| Item | Minimum | Recommended |
|---|---|---|
| Processor | Dual-core, 2 GHz | Quad-core or better |
| Memory (RAM) | 4 GB | 8 GB |
| Disk space | 1 GB free | 2 GB free |
| Display | 1280 x 720 | 1920 x 1080 |
| Network | Needed only for installation and for the GitHub option | Broadband |

The experiments reported in Chapter 8 were run on a laptop with an AMD Ryzen 5 5500U processor.

## 3.2 Software Requirements

All the software used is open source and free of charge. The libraries are installed automatically from the file `requirements.txt` by the setup script.

TABLE: Table S3.2: Software requirements
| Item | Requirement |
|---|---|
| Operating system | Windows 10 or 11, Linux, or macOS |
| Programming language | Python 3.11 or later |
| Cryptography | `cryptography` 48 or later (provides ML-KEM and ML-DSA), `slh-dsa` |
| Quantum computing | Qiskit 2.0 or later |
| Numerical libraries | NumPy 2.0, SciPy 1.13, pandas 2.2, NetworkX 3.3 or later |
| User interface | Streamlit 1.50 or later, Plotly 5.24 or later |
| Plotting | Matplotlib 3.9 or later |
| Testing | pytest 8 or later |
| Editor | Visual Studio Code (any recent version) |
| Web browser | A current version of Chrome, Edge or Firefox |
