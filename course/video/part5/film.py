import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *  # noqa

SCENES = [
 title("Wrap-up", "The whole **system**", "From a client's problem... to a robust design.", [
  "Let us put it all together."]),

 dict(img="hld.png", chip="The whole system", beats=[
  ("Here is our whole system, one last time.", None),
  ("A client came to us with a problem. Their shop broke, and finding the reason took far too long.", (30, 80, 500, 640)),
  ("So we designed a watcher. Monitoring notices the problem, a mailbox carries the alert, and an AI agent investigates, with read-only tools.", (530, 80, 1090, 640)),
  ("The AI thinks with Gemini, through a gateway that logs, caches, and controls every call.", (1120, 80, 1570, 640)),
  ("And around everything: logs, traces, secrets, a private network, and safe releases.", (30, 670, 1570, 875))]),

 lst("The six questions", "Every question, **answered**", [
  ("Parts", "Small services, each with one job"),
  ("Talking", "A mailbox for alerts, private roads for data"),
  ("Failure", "The AI finds the cause. The shop keeps working."),
  ("Growth", "The shop adds copies. The AI stays small."),
  ("Cost", "Sleep when idle, pay per word"),
  ("Safety", "Read-only robots, Secret Manager, guardrails")], [
  "Remember the six questions from Part 1? Let us answer them.",
  "Parts... small services, each with one job. Talking... a mailbox for alerts, and private roads for data. Failure... the AI finds the cause in minutes, and the shop keeps working. Growth... the shop adds copies of itself, and the AI stays small, because it is not in the customer's path. Cost... everything sleeps when idle, and we pay Gemini per word. And Safety... read-only robots, passwords in Secret Manager, and guardrails in front of the AI."]),

 title("That was", "**AI system design**", "A real problem. A clear design. Built, broken, and fixed on Google Cloud.", [
  "And that... was AI system design.",
  "We started with a real problem. We designed a solution, piece by piece. We built it on Google Cloud. We broke it on purpose. And we watched the AI find the cause, safely, cheaply, and in minutes.",
  "All the commands are in commands dot M D, and all the code is in the repository. Try it yourself, break it yourself, and watch your own AI responder fix it. And when you are done, delete the project, so the bill stops. Thank you for learning with me. See you in the next one."]),
]
