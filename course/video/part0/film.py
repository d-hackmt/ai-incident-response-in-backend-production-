import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *  # noqa

SCENES = [
 title("AI system design · crash course", "AI **incident responder**", "A real shop on Google Cloud... and an AI that looks after it.", [
  "Hello everyone, and welcome.",
  "In this crash course, we will learn system design... by solving a real problem, for a real kind of client. We will take a small online shop, find out why it breaks, and design a system that fixes it... with the help of AI.",
  "Everything you will see is real. Real cloud services, real errors, and real answers from the AI. The video is made from screenshots and terminal output, that we captured while we built it."]),

 lst("Today's agenda", "Four parts, **step by step**", [
  ("Part 1", "System design, and the client's problem"),
  ("Part 2", "Our solution, and the architecture"),
  ("Part 3", "Building it on Google Cloud"),
  ("Part 4", "The AI responders at work")], [
  "Here is our plan for today. We will go slowly, one part at a time.",
  "In Part 1, we learn what system design is, and why we need it. Then we meet our client, and see their problem with our own eyes. In Part 2, we design our solution, and draw the architecture. In Part 3, we build it on Google Cloud, one piece at a time. And in Part 4, we watch the AI responders at work, and talk about cost, and safe releases."]),

 title("One rule for the whole course", "All on **Google Cloud**", "No servers in our room. Nothing installed on our laptop.", [
  "One small rule, before we start.",
  "Everything in this course runs on Google Cloud. We type our commands in Cloud Shell, the terminal that lives inside the Google Cloud website. So you do not need to install anything on your own computer.",
  "And every command we run is written in one file, called commands dot M D, in the same order. So you can follow along, step by step. Alright... let us begin."]),
]
