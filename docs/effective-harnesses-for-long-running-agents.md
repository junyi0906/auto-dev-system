# Effective harnesses for long-running agents

> Source: Anthropic Engineering Blog
> URL: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
> Date: 2024/2025

---

As AI agents become more capable, developers are increasingly asking them to take on complex tasks requiring work that spans hours, or even days. However, getting agents to make consistent progress across multiple context windows remains an open problem.

The core challenge of long-running agents is that they must work in discrete sessions, and each new session begins with no memory of what came before. Imagine a software project staffed by engineers working in shifts, where each new engineer arrives with no memory of what happened on the previous shift. Because context windows are limited, and because most complex projects cannot be completed within a single window, agents need a way to bridge the gap between coding sessions.

We developed a two-fold solution to enable the Claude Agent SDK to work effectively across many context windows: an **initializer agent** that sets up the environment on the first run, and a **coding agent** that is tasked with making incremental progress in every session, while leaving clear artifacts for the next session.

## The long-running agent problem

The Claude Agent SDK is a powerful, general-purpose agent harness adept at coding, as well as other tasks that require the model to use tools to gather context, plan, and execute. It has context management capabilities such as compaction, which enables an agent to work on a task without exhausting the context window.

However, compaction isn't sufficient. Out of the box, even a frontier coding model like Opus 4.5 running on the Claude Agent SDK in a loop across multiple context windows will fall short of building a production-quality web app if it's only given a high-level prompt, such as "build a clone of Claude.ai."

**Claude's failures manifested in two patterns:**

1. **Agent tries to do too much at once** — essentially to attempt to one-shot the app. Often, this led to the model running out of context in the middle of its implementation, leaving the next session to start with a feature half-implemented and undocumented.

2. **Agent declares victory too early** — After some features had already been built, a later agent instance would look around, see that progress had been made, and declare the job done.

## The two-part solution

**1. Initializer Agent** — The very first agent session uses a specialized prompt that asks the model to set up the initial environment:
- An `init.sh` script
- A `claude-progress.txt` file that keeps a log of what agents have done
- An initial git commit that shows what files were added

**2. Coding Agent** — Every subsequent session asks the model to make incremental progress, then leave structured updates.

The key insight: finding a way for agents to quickly understand the state of work when starting with a fresh context window, accomplished with `claude-progress.txt` and git history.

## Feature list

To address the problem of the agent one-shotting an app or prematurely considering the project complete, we prompted the initializer agent to write a comprehensive file of feature requirements expanding on the user's initial prompt. In the Claude.ai clone example, this meant over 200 features, such as "a user can open a new chat, type in a query, press enter, and see an AI response." These features were all initially marked as "failing" so that later coding agents would have a clear outline of what full functionality looked like.

```json
{
  "category": "functional",
  "description": "New chat button creates a fresh conversation",
  "steps": [
    "Navigate to main interface",
    "Click the 'New Chat' button",
    "Verify a new conversation is created",
    "Check that chat area shows welcome state",
    "Verify conversation appears in sidebar"
  ],
  "passes": false
}
```

We prompt coding agents to edit this file only by changing the status of a `passes` field, and we use strongly-worded instructions like "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality." **JSON is used** as the model is less likely to inappropriately change or overwrite JSON files compared to Markdown files.

## Incremental progress

Given this initial environment scaffolding, the next iteration of the coding agent was then asked to work on only **one feature at a time**. This incremental approach turned out to be critical.

Once working incrementally, it's essential that the model leaves the environment in a clean state after making a code change. The best way to elicit this behavior: ask the model to commit its progress to git with descriptive commit messages and write summaries of its progress in a progress file. This allows the model to use git to revert bad code changes and recover working states of the codebase.

## Testing

One final major failure mode: Claude's tendency to mark a feature as complete without proper testing. Absent explicit prompting, Claude tends to make code changes, and even do testing with unit tests or curl commands against a development server, but would fail to recognize that the feature didn't work end-to-end.

Providing Claude with browser automation tools (e.g., Puppeteer MCP) to test as a human user would dramatically improved performance. Screenshots taken through the Puppeteer MCP as it tested the Claude.ai clone showed Claude was able to identify and fix bugs that weren't obvious from the code alone.

## Getting up to speed

Every coding agent is prompted to run through a series of steps to get its bearings:

- Run `pwd` to see the directory you're working in
- Read the git logs and progress files to get up to speed on what was recently worked on
- Read the features list file and choose the highest-priority feature that's not yet done to work on

It also helps to ask the initializer agent to write an `init.sh` script that can run the development server, and then run through a basic end-to-end test before implementing a new feature. This ensured that Claude could quickly identify if the app had been left in a broken state, and immediately fix any existing bugs. If the agent had instead started implementing a new feature, it would likely make the problem worse.

## Agent failure modes and solutions

| Problem | Initializer Agent Behavior | Coding Agent Behavior |
|---------|--------------------------|---------------------|
| Claude declares victory too early | Set up a feature list file with structured JSON of end-to-end feature descriptions | Read the feature list file at session start. Choose one feature to work on. |
| Claude leaves environment in broken state | Write initial git repo and progress notes file | Read progress notes and git logs at session start. Run basic test to catch bugs. End session with git commit and progress update. |
| Claude marks features as done prematurely | Set up feature list file | Self-verify all features. Only mark passes: true after careful testing. |
| Claude wastes time figuring out how to run the app | Write init.sh script that runs the development server | Start session by reading init.sh. |

## Future work

It's still unclear whether a single, general-purpose coding agent performs best across contexts, or if better performance can be achieved through a **multi-agent architecture**. Specialized agents like a testing agent, a quality assurance agent, or a code cleanup agent could do an even better job at sub-tasks.

Additionally, this demo is optimized for full-stack web app development. A future direction is to generalize these findings to other fields, such as scientific research or financial modeling.
