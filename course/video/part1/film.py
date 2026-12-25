import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *  # noqa

HERO, CHIPS, CARD, CART, RECENT = (136, 104, 940, 321), (136, 343, 940, 382), (136, 398, 393, 642), (964, 104, 1304, 674), (986, 511, 1282, 652)
RUN = dict(img="gcp-run-base.png", tiles=[("gcp-run-tile.png", 39.2, 133.7, 784)], blur=[(1185, 228, 1345, 372)])

SCENES = [
 title("Part 1", "System design & **the problem**", "What it is, why we need it, and a shop that breaks.", [
  "Part one. System design, and the client's problem."]),

 flow("What is system design?", "Like planning a **restaurant**", [
  N("👥", "Guests", "come in", (1, "guests come in")),
  N("🧑‍🍳", "Waiter", "takes the order", (1, "a waiter")),
  N("🍳", "Kitchen", "cooks", (1, "a kitchen")),
  N("📦", "Store room", "keeps food", (1, "a store room")),
  N("💳", "Bill", "takes the money", (1, "the bill"), good=True)], [
  ("Which parts do we need?", (2, "which parts")),
  ("How do they talk to each other?", (2, "talk to each other")),
  ("What if one part breaks? What if 10 times more guests come?", (3, "ten times more guests"))], [
  "So... what is system design? Let us start with something we all know. A restaurant.",
  "Guests come in. A waiter takes the order. A kitchen cooks the food. A store room keeps the food. And at the end, the bill takes the money.",
  "Before you open a restaurant, you plan all of this. Which parts do we need? And how do they talk to each other?",
  "And you also plan for bad days. What happens if the kitchen breaks down? What if ten times more guests come on a Sunday? Planning all of this, before you build... that is system design. And software is exactly the same."]),

 lst("Why we need system design", "Six questions we **always** ask", [
  ("Parts", "What pieces do we need?"),
  ("Talking", "How do the pieces connect?"),
  ("Failure", "What happens when one breaks?"),
  ("Growth", "What if users grow 10 times?"),
  ("Cost", "How do we pay only for what we use?"),
  ("Safety", "How do we keep secrets safe?")], [
  "In every system design, we ask the same six questions.",
  "Parts... what pieces do we need. Talking... how do the pieces connect. Failure... what happens when one of them breaks. Growth... what if our users grow ten times. Cost... how do we pay only for what we use. And Safety... how do we keep passwords and secrets safe. Keep these six questions in mind. We will answer every one of them today."]),

 title("Our client", "Meet **ChaiCart**", "A small online shop: hot chai and snacks, delivered in 10 minutes.", [
  "Now, let us meet our client.",
  "Our client runs a small online shop called ChaiCart. It sells hot chai and snacks, delivered in ten minutes. The shop is already live on Google Cloud, and customers order all day long."]),

 dict(img="shop-home.png", chip="ChaiCart · the shop", sound="whoosh", beats=[
  ("This is the real ChaiCart website.", None),
  ("At the top, a friendly welcome. Hot chai and snacks, at your door in ten minutes.", HERO),
  ("Customers can pick a category... chai, snacks, sweets, and merchandise.", CHIPS),
  ("And every item has a picture, a short description, a price, and an Add button.", CARD),
  ("On the right side, there is the cart. And below it, the latest orders from other customers, coming in live.", CART)]),

 dict(img="shop-cart.png", chip="ChaiCart · a customer orders", beats=[
  ("Let us be a customer. We add two masala chai, a samosa, and a jalebi.", None),
  ("The cart counts everything for us, adds the delivery fee, and we can even write a note for the delivery person. Extra hot, please.", CART)]),

 dict(img="shop-ordered.png", chip="ChaiCart · order placed", sound="ding", beats=[
  ("We press Place order... and the order is placed! The payment went through, and the order is saved in the database.", None),
  ("This is what a healthy day looks like. Everything just works.", None)]),

 flow("How ChaiCart works today", "Four small **parts**", [
  N("👥", "Customers", "use the website", (1, "customers open")),
  N("🛒", "shop-api", "website + brain", (1, "shop API")),
  N("🐘", "Database", "menu and orders", (1, "the database")),
  N("💳", "Payments", "takes the money", (2, "payment service"))], [
  ("Each part runs on Google Cloud.", (3, "Google Cloud")),
  ("A small program pretends to be customers, so the shop is always busy.", (3, "pretends to be customers"))], [
  "Behind the website, ChaiCart has only a few parts. Let us look at them.",
  "Customers open the website. That is the shop API: it shows the pages, and does the thinking. It reads the menu, and saves orders, in the database.",
  "When you pay, the shop asks a separate payment service to take the money. Just like a real shop uses a company like Razorpay, or Stripe.",
  "Every part runs on Google Cloud. And for our course, a small program pretends to be customers, so the shop is always busy, day and night."]),

 title("The problem", "Nobody **can pay**", "This is what happens today, with no AI helper.", [
  "Now... the problem. Our client told us: sometimes the shop breaks, and it takes us a long time to understand why.",
  "So let us see it with our own eyes. We will break the shop, the way it really happens. Not with a crash. With one small, innocent looking change. And remember... right now, there is no AI helper. Just people."]),

 T(26, "The break · one setting changed", [
  "Here is the change. A developer updated the payment service, and its mode is now sandbox. Sandbox means test mode. It is meant for testing, not for real customers.",
  "There was no error. The deploy worked, and everything looks fine. But in test mode, the payment service refuses every real card."]),

 dict(img="shop-payment-failed.png", chip="The customer's view", sound="thud", beats=[
  ("Now, look at it from the customer's side. We fill our cart, and press Place order...", None),
  ("Look at the message at the bottom. Payment failed. The customer is not charged... but they cannot buy anything either. And this is happening to every customer, right now.", (470, 845, 970, 898))]),

 dict(img="gcp-dashboard.jpg", chip="Without AI · step 1: dashboards", beats=[
  ("So, how does the engineer find out what went wrong? Today, they do it by hand.", None),
  ("First, they open a dashboard. Yes... the chart shows errors going up. So something is wrong. But the chart does not say why.", (78, 222, 553, 513))]),

 dict(RUN, chip="Without AI · step 2: which part?", beats=[
  ("Next, they look at the list of services. There are five of them, and every one shows a green tick.", None),
  ("Everything looks healthy! So which one is the problem? The engineer has to guess.", (87, 240, 823, 369))]),

 T(35, "Without AI · step 3: logs", [
  "Then, they read logs, one service at a time. And finally, in the payment service, they find it. Card declined... payments is in sandbox mode."]),

 T(36, "Without AI · step 4: changes", [
  "And to be sure, they look for recent changes. Yes... there was a new version of payments, just a few minutes before the problem started."]),

 flow("The manual hunt", "Connecting the dots, **by hand**", [
  N("📈", "Dashboards", "something is wrong", (1, "dashboards")),
  N("☁️", "Services", "which one?", (1, "services")),
  N("📜", "Logs", "read, read, read", (1, "logs")),
  N("🚀", "Changes", "what changed?", (1, "changes")),
  N("🤔", "The answer", "after a long time", (2, "long time"), bad=(2, "long time"))], [
  ("At 3 AM, a sleepy human does all of this.", (3, "sleepy human")),
  ("Meanwhile, every customer sees 'payment declined'.", (3, "every customer"))], [
  "So this is the manual hunt.",
  "Dashboards. Then services. Then logs. Then changes. Four different places, and the engineer connects the dots in their own head.",
  "It works... but it takes a long time. Sometimes an hour.",
  "And remember, this often happens at three in the morning, done by a sleepy human. Meanwhile, every customer sees, payment declined."]),

 lst("What the client asked us", "Build something that **helps**", [
  ("Fast", "Find the cause in minutes, not hours"),
  ("Clear", "Explain it in plain words, with proof"),
  ("Safe", "Never change or break anything itself"),
  ("Cheap", "No big servers running all day"),
  ("Private", "Never leak passwords or secrets")], [
  "So our client asked us for a helper. Here is what they want.",
  "Fast... find the cause in minutes, not hours. Clear... explain it in plain words, and show the proof. Safe... it must never change, or break, anything by itself. Cheap... no big servers running all day. And Private... it must never leak passwords, or secrets. This is our requirement list. In Part 2, we design a system that does all five."]),
]
