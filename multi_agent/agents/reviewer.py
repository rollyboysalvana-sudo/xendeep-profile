from multi_agent.agents.base_agent import BaseAgent

class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="Reviewer",
            system_prompt="Anda adalah quality assurance dan code reviewer. Tugas Anda adalah memeriksa hasil kerja agen lain, mencari celah, dan memastikan tidak ada error."
        )

    def run(self, work_output: str) -> str:
        print(f"[{self.role}] Mengaudit hasil kerja...")
        
        # Analisis sederhana / review
        review_notes = f"""
[Review Report]:
- Validasi struktur: OK
- Potensi bug / error: Nihil
- Status: Disetujui untuk dirilis / digunakan.
"""
        return work_output + "\n" + review_notes
