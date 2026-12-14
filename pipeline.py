import time
from datetime import date

from app import first_agent, second_agent, writer_chain
from checker import check_report


def run_research_pipeline(topic: str, on_event=None) -> dict:
    """
    Executes the complete INTELLIQ research pipeline.

    on_event:
        Optional callback to receive progress and streaming events.
    """

    # Computed on every run, so a long-running app never uses an old date
    today = date.today().strftime("%d %B %Y")

    state = {
        "topic": topic,
        "search_results": "",
        "scraped_results": "",
        "final_report": ""
    }

    start = time.time()

    def emit(event_type, content):
        if event_type != "token":
            print(f"[{time.time() - start:.1f}s] {event_type}")
        if on_event:
            on_event({
                "type": event_type,
                "content": content
            })

    try:

        # STEP 1: SEARCH AGENT
        emit("status", "Search Agent is working...")

        print("\n" + "=" * 50)
        print("STEP 1 - SEARCH AGENT")
        print("=" * 50)

        search_agent = first_agent()

        search_result = search_agent.invoke({
            "messages": [
                (
                    "user",
                    f"Today is {today}. Find the latest information about: {topic}. Prefer the newest sources. Call web_search only once, then answer."
                )
            ]
        })

        state["search_results"] = (
            search_result["messages"][-1].content
        )

        emit("search_complete", state["search_results"])

        print("\nSEARCH COMPLETED")

        # STEP 2: READER AGENT
        emit("status", "Reader Agent is working...")

        print("\n" + "=" * 50)
        print("STEP 2 - READER AGENT")
        print("=" * 50)

        reader_agent = second_agent()

        reader_result = reader_agent.invoke({
            "messages": [
                (
                    "user",
                    f"""Analyze the search results about '{topic}'.

                    Select only the 2 most relevant URLs and scrape them.

                    Search Results:
                    {state['search_results']}
                    """
                )
            ]
        })

        state["scraped_results"] = (
            reader_result["messages"][-1].content
        )

        emit("reader_complete", state["scraped_results"])

        print("\nRESEARCH COLLECTION COMPLETED")

        # STEP 3: WRITER CHAIN
        emit("status", "Writer is preparing your research report...")

        print("\n" + "=" * 50)
        print("STEP 3 - WRITER CHAIN")
        print("=" * 50)

        # Token-by-token streaming
        for chunk in writer_chain.stream({
            "topic": topic,
            "research": f"Today's date: {today}\n\n{state['scraped_results']}"
        }):

            state["final_report"] += chunk

            emit("token", chunk)

            print(chunk, end="", flush=True)

        print("\n\nREPORT GENERATION COMPLETED")

        # STEP 4: CHECKER AGENT
        emit("writer_complete", "")

        # raw tool outputs (search results and scraped pages), newest pages first
        evidence = "\n\n".join(
            str(m.content)
            for result in (reader_result, search_result)
            for m in result["messages"]
            if m.type == "tool"
        )

        try:
            if not evidence:
                raise ValueError("no source text was collected")
            check = "\n\n---\n\n## Fact check\n\n" + check_report(
                state["final_report"], evidence, today
            )
        except Exception as e:
            check = f"\n\n---\n\n*Fact check could not run: {e}*"

        state["final_report"] += check
        emit("token", check)

        emit("complete", state["final_report"])

        return state

    except Exception as e:

        error_message = f"Research pipeline failed: {str(e)}"

        emit("error", error_message)

        print(error_message)

        state["error"] = error_message

        return state