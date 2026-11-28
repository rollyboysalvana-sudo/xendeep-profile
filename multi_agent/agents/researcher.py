from multi_agent.agents.base_agent import BaseAgent
from multi_prov.discovery import get_discovery_engine

class ResearcherAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="Researcher",
            system_prompt="Anda adalah agen peneliti senior. Tugas Anda adalah mencari informasi, referensi, atau data relevan menggunakan engine pencarian."
        )
        self.discovery_engine = get_discovery_engine('duckduckgo')

    def run(self, task_instruction: str) -> str:
        print(f"[{self.role}] Melakukan investigasi web untuk: '{task_instruction}'")
        # Menggunakan modul search engine yang sudah kita buat sebelumnya
        search_result = self.discovery_engine.search(task_instruction)
        
        results = search_result.get("results", [])
        summary = f"Ditemukan {len(results)} referensi terkait '{task_instruction}':\n"
        for item in results[:5]:
            if isinstance(item, dict):
                summary += f"- {item.get('title')}: {item.get('url')}\n"
            else:
                summary += f"- {item}\n"
                
        return summary
