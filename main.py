from dotenv import load_dotenv

from app.agent.graph import create_blog_agent

load_dotenv()


def main():
    print("=== Blog Agent Initialized ===")

    topic = input("Enter the blog topic: ")
    if not topic:
        print("No topic provided. Exiting.")
        return

    agent = create_blog_agent()

    # Initialize State
    config = {"configurable": {"thread_id": "1"}}
    initial_state = {
        "topic": topic,
        "revision_count": 0,
        "human_approved": False,
        "status": "started",
    }

    # Run until breakpoint (human approval)
    print("--- Running Agent Workflow ---")
    for event in agent.stream(initial_state, config):
        for node, _ in event.items():
            print(f"Node '{node}' completed.")

    # Check if we are at a breakpoint
    snapshot = agent.get_state(config)
    if snapshot.next:
        print("\n=== HUMAN APPROVAL REQUIRED ===")
        print(f"Topic: {snapshot.values['topic']}")
        print(f"Critique: {snapshot.values['critique']}")
        print("\nDraft Content:")
        print("-" * 20)
        print(snapshot.values["draft"])
        print("-" * 20)

        choice = input("\nApprove for publication? (yes/feedback/no): ").lower()

        if choice == "yes":
            agent.update_state(
                config, {"human_approved": True}, as_node="human_approval"
            )
            print("--- Approved. Resuming for publication ---")
            for event in agent.stream(None, config):
                print(event)
        elif choice == "no":
            print("--- Rejected. Ending workflow ---")
        else:
            # Assume feedback
            feedback = input("Enter your feedback for the writer: ")
            agent.update_state(
                config,
                {"human_feedback": feedback, "human_approved": False},
                as_node="human_approval",
            )
            # We would need to loop back to writer here.
            # In a production app, we'd handle the loop more elegantly.
            print("--- Feedback provided. Please rerun to see revisions ---")


if __name__ == "__main__":
    main()
