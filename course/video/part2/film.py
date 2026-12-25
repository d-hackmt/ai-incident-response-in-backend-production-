import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *  # noqa

SCENES = [
 title("Part 2", "The **solution**", "From the client's wish list... to an architecture.", [
  "Part two. Our solution, and the architecture."]),

 flow("The idea", "An AI that **investigates first**", [
  N("🚨", "Alert", "Google notices", (1, "Google Cloud notices")),
  N("📬", "Mailbox", "Pub/Sub", (1, "a mailbox")),
  N("🤖", "AI agent", "checks the evidence", (2, "our AI agent")),
  N("📝", "Report", "cause + fix", (2, "writes a report"), good=True),
  N("👩‍💻", "Human", "applies the fix", (3, "a human"), good=True)], [
  ("Nobody has to click anything to start it.", (2, "Nobody")),
  ("The AI suggests. A human decides.", (3, "A human decides"))], [
  "Here is our idea, in one picture.",
  "When something goes wrong, Google Cloud notices, and drops an alert into a mailbox.",
  "Our AI agent picks it up right away. It checks the evidence, the same four places our engineer checked by hand. Nobody has to click anything to start it. Then it writes a report: what broke, the proof, and a safe fix.",
  "And then a human reads it, and applies the fix. The AI suggests. A human decides."]),

 lst("From wishes to design", "Every wish becomes **a decision**", [
  ("Fast", "An alert wakes the AI within seconds"),
  ("Clear", "A report with the proof, in plain words"),
  ("Safe", "The AI's tools can only read, never change"),
  ("Cheap", "The AI sleeps when nothing is broken"),
  ("Private", "Guardrails hide secrets before AI reads")], [
  "Now, let us turn the client's wishes into design decisions. This is the heart of system design.",
  "Fast... an alert wakes the AI within seconds. Clear... the AI writes a report, with the proof, in plain words. Safe... the AI's tools can only read. They can never change anything. Cheap... the AI sleeps, and costs almost nothing, when nothing is broken. And Private... guardrails hide passwords and secrets, before the AI ever reads them."]),

 dict(img="hld.png", chip="The architecture (HLD)", sound="whoosh", beats=[
  ("Here is the full architecture. This is called the high level design, or H L D. It shows the big parts, and how they talk.", None),
  ("On the left, in orange, is ChaiCart, the shop. Customers, the shop API, the payment service, the database, and our pretend customers.", (30, 80, 500, 640)),
  ("In the middle, in purple, is the watcher. This is everything we are adding.", (530, 80, 1090, 640)),
  ("Cloud Monitoring watches the shop. When it sees a problem, it sends an alert into Pub/Sub, our mailbox.", (570, 130, 710, 490)),
  ("Pub/Sub pushes the alert to the AI agent. The agent uses its MCP tools to read the evidence, and saves its report in Firestore.", (770, 120, 1090, 610)),
  ("On the right, in green, is the AI brain. The agent never calls the model directly. Every question goes through Bifrost, our AI gateway, to Gemini. Bifrost also keeps a cache, in Valkey, for repeated questions.", (1120, 80, 1570, 640)),
  ("And at the bottom are the helpers that every good system needs. Logging and Trace, to see what happened. Cloud Build, to ship new versions safely. Artifact Registry, to keep our app images. Secret Manager, for passwords. And a private network.", (30, 670, 1570, 875))]),

 flow("One alert, step by step", "Follow **one alert**", [
  N("📈", "1. Monitoring", "sees errors", (1, "Monitoring sees")),
  N("📬", "2. Pub/Sub", "holds the alert", (1, "Pub/Sub")),
  N("🤖", "3. Agent", "wakes up", (2, "the agent wakes")),
  N("🔌", "4. Tools", "metrics, logs...", (2, "its tools")),
  N("✨", "5. Gemini", "via Bifrost", (3, "asks Gemini")),
  N("🗂️", "6. Firestore", "report saved", (3, "Firestore"), good=True)], [
  ("Each step does one small job.", (4, "one small job")),
  ("If one step is slow, the others still work.", (4, "the others still work"))], [
  "Let us follow one single alert, from start to end.",
  "First, Cloud Monitoring sees errors in the shop. It puts an alert into Pub/Sub, our mailbox.",
  "Pub/Sub delivers it, and the agent wakes up. It calls its tools, to read metrics, service health, recent changes, and logs.",
  "With that evidence, it asks Gemini to think, through Bifrost. And the final report is saved in Firestore, where our team can read it.",
  "Notice that each step does one small job. This is a key system design idea. Because the parts are separate, if one step is slow, the others still work."]),

 lst("The most important idea", "The AI is **not** in the shop's path", [
  ("Shop path", "Every customer click. Must be fast. Grows with customers."),
  ("AI path", "Only when something breaks. A few times a day."),
  ("So", "The shop gets many copies. The AI needs very little.")], [
  "Now, here is the most important design idea of this whole course.",
  "There are two paths. The shop path, is every customer click. It must be fast, and it grows with customers. The AI path, runs only when something breaks. Maybe a few times a day. So the shop needs many copies of itself on a busy day. But the AI needs very little. If the AI is slow, or even down, customers can still order. The AI never sits between a customer and their chai."]),

 lst("Quick maths", "Back of the **envelope**", [
  ("Shop", "10,000 orders an hour"),
  ("Incidents", "about 5 on a bad day"),
  ("Each", "about 7 Gemini calls"),
  ("Daily", "about 35 calls... about 30 rupees")], [
  "Let us do some quick, rough maths. Engineers call this, back of the envelope.",
  "Shop... say it gets ten thousand orders an hour. That is the shop's job. Incidents... on a bad day, maybe five. That is the AI's job. Each investigation uses about seven calls to Gemini. Daily, that is about thirty five calls. At about one cent per call, that is around thirty rupees a day. This is why the AI side can stay small, and cheap."]),

 dict(img="lld.png", chip="Inside the agent (LLD)", sound="whoosh", beats=[
  ("Now let us zoom into the agent itself. This is the low level design, or L L D. It shows how one part works on the inside.", None),
  ("The top row is the agent's brain, built with LangGraph. Think of it as a small flowchart, that the AI walks through.", (30, 80, 1570, 410)),
  ("First, the input guard checks the question. If someone tries to trick the AI, it is blocked right here.", (200, 200, 360, 380)),
  ("Then, the AI thinks, using Gemini Flash. It decides which tool to use. It runs the tool. And the tool guard cleans the result, hiding any passwords, before the AI reads it. This loop can repeat, but only six times. After six tools, the AI must give its answer. That keeps it fast, and cheap.", (400, 60, 1010, 380)),
  ("Finally, the output guard makes sure the answer never suggests something dangerous, like deleting things. And the report is saved.", (1140, 200, 1540, 380)),
  ("Bottom left are the four tools. Metrics, service status, recent deploys, and logs. They run with their own robot account, that can only read.", (30, 440, 770, 875)),
  ("And bottom right is Bifrost, the gateway. If Gemini Flash fails, it falls back to Gemini Pro. It caches answers, logs every request, and sends traces.", (800, 440, 1570, 875))]),

 lst("Tech stack · Google Cloud", "The **cloud** parts", [
  ("Cloud Run", "runs every service, grows and shrinks"),
  ("Cloud SQL", "the shop's database"),
  ("Pub/Sub", "the alert mailbox"),
  ("Firestore", "the AI's reports"),
  ("Monitoring", "metrics, alerts, logs, traces"),
  ("Cloud Build", "builds and ships safely")], [
  "Here is our tech stack. First, the Google Cloud parts.",
  "Cloud Run runs every service, and grows and shrinks by itself. Cloud SQL is the shop's database. Pub/Sub is the alert mailbox. Firestore stores the AI's reports. Monitoring gives us metrics, alerts, logs, and traces. And Cloud Build builds and ships new versions, safely."]),

 lst("Tech stack · AI", "The **AI** parts", [
  ("Gemini", "the brain, on Vertex AI"),
  ("LangGraph", "the agent's step by step plan"),
  ("MCP", "a standard way to give AI tools"),
  ("Bifrost", "the gateway in front of Gemini"),
  ("DeepEval", "the exam the AI must pass")], [
  "And now, the AI parts.",
  "Gemini is the brain, running on Vertex AI. LangGraph gives the agent its step by step plan. MCP is a standard way to give an AI its tools. Bifrost is the gateway in front of Gemini. And DeepEval is the exam the AI must pass, before any new version goes live. We will see every one of these, in action."]),

 dict(img="console-home.png", chip="What the team sees", sound="ding", beats=[
  ("And this is what our client's team will see. The incident console.", None),
  ("On the left, every incident the AI investigated, all by itself. Open, or resolved.", (118, 161, 474, 842)),
  ("And there is also a box, where an engineer can ask the AI a question directly. In Part 3, we build all of this on Google Cloud.", None)]),
]
