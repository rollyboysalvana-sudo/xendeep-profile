import sys
from multi_agent.orchestrator import Orchestrator

def main():
    print("=== MULTI-AGENT TASK ORCHESTRATOR ===")
    if len(sys.argv) > 1:
        goal = " ".join(sys.argv[1:])
    else:
        goal = input("Masukkan goal atau tugas yang ingin diselesaikan agen: ").strip()
        
    if not goal:
        print("Goal tidak boleh kosong.")
        return
        
    orch = Orchestrator()
    orch.execute_workflow(goal)

if __name__ == "__main__":
    main()
