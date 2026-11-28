from multi_agent.agents.base_agent import BaseAgent

class CoderAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="Coder",
            system_prompt="Anda adalah senior software engineer. Tugas Anda adalah menulis kode bersih, efisien, dan sesuai standar dalam satu file runnable."
        )

    def run(self, task_instruction: str) -> str:
        print(f"[{self.role}] Menulis kode untuk instruksi: '{task_instruction}'")
        
        # Contoh draf kode otomatis berdasarkan instruksi tugas
        code_snippet = f"""
# --- Draf Kode Otomatis oleh Coder Agent ---
# Instruksi: {task_instruction}

def generated_solution():
    print("Menjalankan solusi untuk: {task_instruction}")
    # TODO: Implementasikan logika utama di sini
    return True

if __name__ == "__main__":
    generated_solution()
"""
        return f"Kode berhasil disusun:\n```python\n{code_snippet}\n```"
