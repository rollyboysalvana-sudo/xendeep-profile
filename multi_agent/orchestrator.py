from multi_agent.agents.researcher import ResearcherAgent
from multi_agent.agents.coder import CoderAgent
from multi_agent.agents.reviewer import ReviewerAgent

class Orchestrator:
    def __init__(self):
        self.researcher = ResearcherAgent()
        self.coder = CoderAgent()
        self.reviewer = ReviewerAgent()

    def execute_workflow(self, goal: str):
        print(f"\n[ORCHESTRATOR] Menerima Goal Utama: '{goal}'\n" + "="*50)
        
        # Langkah 1: Research / Kumpul Data
        print("\n--- STEP 1: RESEARCH ---")
        research_data = self.researcher.run(goal)
        print(research_data)
        
        # Langkah 2: Coder / Eksekusi Pembuatan Solusi/Kode
        print("\n--- STEP 2: CODING / BUILDING ---")
        code_output = self.coder.run(f"Buat solusi berdasarkan riset berikut: {goal}")
        print(code_output)
        
        # Langkah 3: Reviewer / Audit Hasil
        print("\n--- STEP 3: REVIEW & QA ---")
        final_result = self.reviewer.run(code_output)
        print(final_result)
        
        print("\n" + "="*50 + "\n[ORCHESTRATOR] Seluruh tahapan pipeline selesai!")
        return final_result
