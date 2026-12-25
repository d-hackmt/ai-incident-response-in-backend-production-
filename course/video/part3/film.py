import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *  # noqa

APIS = dict(img="gcp-apis-base.png", tiles=[("gcp-apis-tile.png", 0, 229.2, 784)])
IAM = dict(img="gcp-iam-base.png", tiles=[("gcp-iam-tile.png", 39.2, 171.9, 784)])
RUN = dict(img="gcp-run-base.png", tiles=[("gcp-run-tile.png", 39.2, 133.7, 784)], blur=[(1185, 228, 1345, 372)])

SCENES = [
 title("Part 3", "Build it on **Google Cloud**", "One piece at a time. Every command is in commands.md.", [
  "Part three. Let us build it, on Google Cloud."]),

 lst("The build plan", "Seven **steps**", [
  ("Step 1", "A project, and its services switched on"),
  ("Step 2", "Choose a region, think about cost"),
  ("Step 3", "One robot account per service"),
  ("Step 4", "A private network"),
  ("Step 5", "Images, and the data layer"),
  ("Step 6", "Put the shop and the AI online"),
  ("Step 7", "Eyes and ears: alerts and dashboards")], [
  "Here is our plan. Seven steps.",
  "Step 1, a project, with its services switched on. Step 2, we choose a region, and think about cost. Step 3, one robot account for each service. Step 4, a private network. Step 5, our app images, and the data layer. Step 6, we put the shop and the AI online. And Step 7, eyes and ears: alerts and dashboards."]),

 T(1, "Step 1 · a new project", [
  "In Google Cloud, everything lives inside a project. Think of it as a big box, that holds all our services, and the bill. We create one, called system design."]),
 T(2, "Step 1 · billing", [
  "Then we link a billing account to it. No billing, no cloud. Google needs to know who pays."]),
 T(3, "Step 1 · switch services on", [
  "Now, a surprise for many beginners. Every Google Cloud service is switched off, until you turn it on. So we switch on everything we need, in one command. Cloud Run, Cloud SQL, Pub/Sub, Secret Manager, Monitoring, and more."]),
 dict(APIS, chip="Step 1 · the APIs page", beats=[
  ("Here they are, in the console. This page lists every service we switched on.", None),
  ("And it even shows how much each one is used. Cloud Build, Logging, Cloud Run... all busy, building our system.", (100, 476, 784, 604))]),

 T(4, "Step 1 · our first error!", [
  "Next, a budget alert. And look... our very first error. Why? Because our billing account uses Indian rupees, and we asked for dollars. Real projects are full of small surprises like this."]),
 T(5, "Step 1 · budget alert", [
  "So we ask for two thousand five hundred rupees instead. Now Google will email us at fifty, ninety, and one hundred percent. But remember... a budget only sends an email. It does not stop spending. So always clean up after a demo."]),

 lst("Step 2 · choosing a region", "Where should it **live**?", [
  ("Speed", "Mumbai is closer to Indian users"),
  ("Price", "Iowa, us-central1, is one of the cheapest"),
  ("GPU", "Mumbai said no... Iowa said yes"),
  ("Choice", "For learning: everything in us-central1")], [
  "Step 2. Where should our system live? Google Cloud has regions all over the world.",
  "Speed... Mumbai is closer to Indian users, so pages load faster. Price... Iowa, called us-central1, is one of the cheapest regions. GPU... we asked for a GPU in Mumbai, and Google said no. In Iowa, Google said yes. Choice... for a real Indian shop, we would keep the website in Mumbai. But for learning, cheap and simple wins. So everything goes to us-central1."]),

 T(6, "Step 2 · GPUs are rare", [
  "Here is that GPU story. We first tried to run our own AI model, on a GPU. A brand new project gets zero GPUs. So Google refused."]),
 T(9, "Step 2 · asking for a GPU", [
  "We asked Google for one GPU. Mumbai... denied. Iowa... approved. Lesson: GPUs are rare. Real teams ask for them days before they need them."]),

 lst("Step 2 · a big cost decision", "Our own GPU, or **Gemini**?", [
  ("Own GPU", "Pay for every second it is awake. Quota. Big images."),
  ("Gemini", "Pay per word. No setup. Google's best models."),
  ("Our pick", "Gemini: perfect for a few calls a day")], [
  "Getting the GPU made us think about cost. And this is a real system design decision.",
  "Own GPU... we pay for every second the machine is awake, we need quota, and our images become huge. Gemini... we pay only for the words we send, there is nothing to set up, and we get Google's best models. Our pick... Gemini. Remember the quick maths: only about thirty five AI calls a day. For that, an API is much cheaper, and simpler, than our own GPU."]),

 T(12, "Step 3 · robot accounts", [
  "Step 3. Every service gets its own robot account. In Google Cloud, this is called a service account. And each robot gets only the permissions it needs. Look at the AI's toolbox, the M C P robot. It can view metrics, view logs, and view services. Only view. Never change."]),
 dict(IAM, chip="Step 3 · the robots", beats=[
  ("Here they are in the console. One robot for the shop, one for the agent, one for its tools, and one for Bifrost.", (86, 322, 823, 545)),
  ("This idea has a name: least privilege. If one service is ever hacked, the damage stays small.", None)]),

 T(13, "Step 4 · a private network", [
  "Step 4. Our own private network. Think of it as private roads inside Google. The database and the cache will live only on these roads. They have no public address. Nobody on the internet can even knock on their door."]),
 dict(img="gcp-vpc.jpg", chip="Step 4 · our network", beats=[
  ("And here is our network, called aioncall V P C, with its one subnet in our region.", (60, 562, 700, 589))]),

 T(14, "Step 5 · building images in the cloud", [
  "Step 5. Our app images. We do not build them on our laptop. Cloud Build builds them for us, in the cloud, all at the same time, and stores them in Artifact Registry."]),
 T(18, "Step 5 · the data layer", [
  "Then the data layer. A Postgres database, a fast Valkey cache, Firestore for the AI's reports... and all the passwords. Look closely. The passwords are made by the script, and stored straight into Secret Manager. No human ever sees them, and they are never in our code."]),
 dict(img="gcp-sql.jpg", chip="Step 5 · Cloud SQL", beats=[
  ("Here is our database, in Cloud SQL. Look at these two columns.", None),
  ("Public IP address... empty. Private IP address... ten dot twenty one dot thirty two dot three. The database can only be reached from inside our private network.", (515, 236, 765, 264))]),
 dict(img="gcp-secrets.png", chip="Step 5 · Secret Manager", beats=[
  ("And here are our four secrets. Two passwords for Bifrost, the database address with its password, and a secret word for our alert mailbox.", (47, 198, 700, 302))]),

 T(16, "Step 6 · the shop goes online", [
  "Step 6. We put the shop online, on Cloud Run. Cloud Run takes our image, and runs it. It adds more copies when many customers come, and removes them when it is quiet."]),
 dict(RUN, chip="Step 6 · Cloud Run", beats=[
  ("Here are all five services. Shop API, payments, the agent, its tools, and Bifrost.", (87, 240, 823, 369)),
  ("And look at this column. Payments and the M C P tools say, internal. They have no public door at all. Only our own services can call them.", (900, 228, 1000, 372))]),

 T(20, "Step 6 · a real error", [
  "Next, the AI side. And... another real error. Bifrost did not start. Why? When Bifrost starts, it downloads a price list from the internet. But we had sent all its traffic into our private network, which has no exit to the internet."]),
 T(21, "Step 6 · fixed", [
  "The fix: send only private traffic through our network, and let everything else go out normally. Now Bifrost, the tools, and the agent are all online. Every bug we hit is a lesson. That is why we kept them in this course."]),

 T(24, "Step 7 · eyes and ears", [
  "Step 7. Eyes and ears. We create counters from the agent's logs, a dashboard, and the Pub/Sub mailbox, that delivers alerts to our agent. And look at the end... one more error! We tried to give Cloud Monitoring's robot permission to use our mailbox, but that robot did not exist yet. Google only creates it, when you make your first notification channel."]),
 T(25, "Step 7 · alerts wired to the AI", [
  "So we changed the order: first the notification channel, then the permission. It worked. And finally, three alert rules. Shop errors, shop slow, and secret leaked in logs. Each one is connected to the mailbox. So when an alert fires... the AI wakes up."]),
 dict(img="gcp-alerts.png", chip="Step 7 · alert rules", blur=[(615, 75, 775, 158)], beats=[
  ("Here they are in Cloud Monitoring. Three rules, written in PromQL, the same query language many teams already know.", (80, 75, 480, 158))]),

 title("Part 3 · done", "Built, **step by step**", "Seven steps. Real errors. Real fixes.", [
  "And that is it. Our whole system is built, step by step.",
  "We met real errors along the way: rupees instead of dollars, a refused GPU, and a gateway with no road to the internet. And we fixed each one. In Part 4, the fun part. We break the shop again... and this time, the AI responders are watching."]),
]
