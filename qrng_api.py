from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
import math

app = FastAPI()

# Allow frontend (React/HTML) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all (for dev) -> restrict in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def generate_qrng_bits(n_bits: int) -> list[str]:
    if n_bits <= 0:
        return []
    qc = QuantumCircuit(1, 1)
    qc.h(0)
    qc.measure(0, 0)
    sim = AerSimulator()
    compiled = transpile(qc, sim)
    job = sim.run(compiled, shots=n_bits, memory=True)
    result = job.result()
    return result.get_memory(compiled)

def randomness_percentage(bits: list[str]):
    total = len(bits)
    if total == 0:
        return 0.0, 0.0
    count_0, count_1 = bits.count("0"), bits.count("1")
    balance = (1 - abs(count_0 - count_1) / total) * 100
    p0, p1 = count_0 / total, count_1 / total
    entropy = 0
    for p in (p0, p1):
        if p > 0:
            entropy -= p * math.log2(p)
    entropy = (entropy / 1.0) * 100
    return balance, entropy

def generate_otp(n_digits: int):
    bits_needed = math.ceil(math.log2(10**n_digits))
    bits = generate_qrng_bits(bits_needed)
    balance, entropy = randomness_percentage(bits)
    number = int("".join(bits), 2) % (10**n_digits)
    otp = str(number).zfill(n_digits)
    return otp, bits_needed, balance, entropy

@app.get("/generate-otp/{n_digits}")
def get_otp(n_digits: int):
    otp, bits_needed, balance, entropy = generate_otp(n_digits)
    return {
        "otp": otp,
        "digits": n_digits,
        "bits_used": bits_needed,
        "randomness": {
            "balance": round(balance, 2),
            "entropy": round(entropy, 2)
        }
    }
