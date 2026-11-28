# 00. Why I built this

I finished my MASc in Information Systems Security at Concordia in summer 2026. Between coursework, academic projects and my thesis research, I'm comfortable with the theory side of security.

Then an interviewer asked me what production experience I had implementing, maintaining and troubleshooting IAM, doing incident response and triaging security incidents. My honest answer was: not much, at least not on the Microsoft stack.

Over about three months of reading job postings in the cyber domain I kept seeing the same thing. Microsoft identity and access management, SIEM/SOAR, dashboards, incident response, usually with "in a production environment" attached. That's hard to get as a recent graduate, and hard to get if your day job is mostly Linux or a different vendor.

I saw two ways to close the gap:

1. Certifications for the specific skills (SC-300 first, then SC-200).
2. Trial licences, to actually build and break the things those certifications describe.

I'm doing both. This repo is the second part.

## What this is and isn't

It's a lab. One tenant, a handful of test users, trial licences, attacks I simulated myself. The tools are the same ones companies run, but the scale isn't, and there's no business riding on any of it. When a Conditional Access policy is wrong here, I lock out a test account. In a real company it could lock out executives or break a service principal that payroll depends on.

So I don't call this production experience. What I can say is that I've set these things up, watched them misbehave, fixed them, and written down what I'd do differently with real users. Each doc has an "In production I would..." section for that reason.

## Where I started from

About 16 years in telecom before grad school, mostly networks and operations. That helps with the network and troubleshooting parts. The identity and cloud security parts were new.
