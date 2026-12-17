"""Synthetic demo scenarios only. No real numbers, no real people.

Act 1: scam-text campaign, first sighting (cold).
Act 2: same script, rotated number + different amount — a FRESH team
       instance sharing the same memory catches it from memory.
Act 3: RAT phone, fake "System Update" app — then a second victim.
"""

ACT1_SCAM_TEXT = {
    "kind": "text",
    "sender": "+1-555-010-1001",  # fictional 555 number
    "text": (
        "Cash App Alert: $169.89 charge at Online Pay. If not you, "
        "tap the link to dispute within 1 hour: https://example.invalid/dispute"
    ),
}

ACT2_SCAM_TEXT_ROTATED = {
    "kind": "text",
    "sender": "+1-555-010-9876",  # different fictional number
    "text": (
        "Cash App Alert: $212.40 charge at Online Pay. If not you, "
        "tap the link to dispute within 1 hour: https://example.invalid/verify"
    ),
}

ACT3_RAT_PHONE = {
    "kind": "rat_phone",
    "app_name": "System Update",
    "sideloaded": True,
    "permissions": ["accessibility", "device admin", "notification access"],
    "symptoms": ["phone hot", "battery draining", "overnight data spike",
                 "camera indicator flicker"],
    "text": "My phone is hot, battery dying, camera light flickered at 3AM.",
}

ACT3_RAT_PHONE_SECOND_VICTIM = {
    "kind": "rat_phone",
    "app_name": "System Update",
    "sideloaded": True,
    "permissions": ["accessibility", "device admin"],
    "symptoms": ["battery draining", "overnight data spike"],
    "text": "Battery draining fast and data spiked overnight.",
}

# Act 4: CrawlerScout intel. A synthetic public scam-awareness page
# describing the same Cash App script BEFORE any victim reports it.
ACT4_CRAWLER_PAGE_HTML = b"""<html><head><title>Scam alert roundup</title></head>
<body><h1>New text scam warning</h1>
<p>Scammers are sending fake Cash App alerts about a $169.89 charge.
The message says tap the link to dispute within 1 hour and links to
https://example.invalid/dispute?token=secret123 . One reported sender
shape: +1-555-010-1001. Do not tap the link; check the app directly.</p>
</body></html>"""

ACT4_VICTIM_TEXT_AFTER_INTEL = {
    "kind": "text",
    "sender": "+1-555-010-7777",  # never seen; only crawler intel knows it
    "text": (
        "Cash App Alert: $88.10 charge. Tap the link to dispute "
        "within 1 hour: https://example.invalid/dispute"
    ),
}
