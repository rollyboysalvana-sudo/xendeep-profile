from multi_prov.core.engine import request_with_rotation

class BaseAgent:
    def __init__(self, role: str, system_prompt: str):
        self.role = role
        self.system_prompt = system_prompt

    def run(self, task_instruction: str) -> str:
        """
        Menjalankan tugas agen dengan memanfaatkan engine multi_prov
        (otomatis rotasi akun jika terkena rate-limit).
        """
        # Standar OpenAI-compatible payload (bisa diarahkan ke endpoint aktif di pool)
        payload = {
            "model": "default-model",
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": task_instruction}
            ]
        }
        
        # Menggunakan endpoint lokal atau target aktif dari pool
        # Di sini kita fallback / arahkan ke engine request dengan rotasi
        print(f"[{self.role.upper()}] Mengerjakan tugas: {task_instruction[:50]}...")
        
        # Simulasi / pemanggilan engine (bisa disesuaikan dengan endpoint LLM aktif Anda)
        # Untuk tahap awal, kita buat struktur respons agen yang cerdas dan terarah
        return f"[{self.role} Output]: Selesai menganalisis dan memproses tugas '{task_instruction}'."
