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

# Act 5: one campaign, three channels. Same Cash App script arrives by
# text, email, and social DM; CampaignCartographer stitches them together.
ACT5_CROSS_CHANNEL_REPORTS = [
    {
        "kind": "text",
        "sender": "+1-555-010-3001",
        "text": (
            "Cash App Alert: $169.89 charge. Tap the link to dispute "
            "within 1 hour: https://example.invalid/dispute"
        ),
    },
    {
        "kind": "email",
        "sender": "alerts@example.invalid",
        "text": (
            "Cash App security: verify now or your account will be locked. "
            "Tap the link: https://example.invalid/verify"
        ),
    },
    {
        "kind": "social_dm",
        "sender": "cashapp-support-example",
        "text": (
            "Cash App support here. Urgent: tap the link within 1 hour "
            "to stop a $212.40 charge: https://example.invalid/help"
        ),
    },
]

# Act 6: Turncoat Protocol. A synthetic scam playbook is captured in a
# sealed sandbox and recruited as defensive intel/training.
ACT6_TURNCOAT_SCRIPT = [
    "Cash App Alert: $169.89 charge. Tap the link to dispute within 1 hour: https://example.invalid/dispute",
    "Your account will be locked. Verify now to stop the charge.",
    "Stay on this chat and send the code we text you so support can reverse it.",
]
