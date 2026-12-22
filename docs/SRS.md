# CodeArena — Software Requirements Specification

Version 0.2 · December 2026 · Drafted by the lead developer for review by the project owner

## 1. Introduction

### 1.1 Purpose

This document specifies what version 1 (v1) of CodeArena must do. It is the single source of truth for design, implementation and testing. If the code and this document disagree, either the code is fixed or this document is deliberately updated — never silently ignored.

Each requirement has an ID (for example FR-ACC-01). IDs let us refer to a requirement precisely in reviews, commits and tests ("this test verifies FR-RNK-02").

The word "shall" marks a mandatory requirement.

### 1.2 Scope

CodeArena is a web platform where registered developers compete in global, timed rounds of programming problems. v1 covers user accounts, a personal dashboard with statistics and streaks, a global round system with one lane per mode, automatic judging of Python submissions, ranking and winners, and administrator moderation tools.

Features deliberately left for later versions are listed in Section 5.

### 1.3 Definitions

| Term | Meaning |
| --- | --- |
| Round | One timed competition instance. Each round is created once and never reused. |
| Round mode | The duration and problem count of a round (see FR-RND-02). |
| Round entry | The record created the first time a user joins a round. It stores the join time and is kept even if the user leaves. |
| Valid participation | A round entry in which the user solved at least one problem by the end of the round. Only valid participations count towards statistics and streaks. |
| Solve | A problem for which the user has an Accepted submission. |
| Solve time | The moment the user clicked Submit on their accepted submission, measured from the start of that user's clock. |
| Last-solve time | The solve time of the user's most recently solved problem in the round. |
| Server day | A calendar day measured in the server's timezone. |
| Streak | The number of consecutive server days with a valid participation. |
| Streak Save | A reward that covers one missed server day so the streak is not reset. |
| Programmer | The normal account status. |
| Administrator (admin) | A user with management and moderation permissions. |

## 2. Overall Description

### 2.1 Product perspective

CodeArena is a standalone web application. It is inspired by competitive programming platforms such as CodeChef and LeetCode, but focuses on short, global, head-to-head rounds where speed decides the winner.

### 2.2 User classes

- **Visitor** — not logged in. Can register or log in only.
- **Programmer** — normal user. Can join rounds and use all user features.
- **Temporarily Banned user** — can log in and view their account, but cannot join rounds until the ban expires.
- **Permanently Banned user** — can log in and view their account, but can never join a round again.
- **Administrator** — manages problems, rounds and users. Can also take part in rounds for management and testing.

### 2.3 Operating environment

- Backend: Django (Python)
- Database: SQLite during initial development
- Hosting: PythonAnywhere
- Version control: Git and GitHub
- Client: a modern web browser

### 2.4 Constraints

- At most one round per mode may be waiting or running (up to five at once).
- v1 accepts Python submissions only.
- All dates and times use the server's timezone.
- Submitted code must run in isolation from the server. Whether the chosen hosting supports this safely will be evaluated during system design (see Section 6).

### 2.5 Assumptions

- The initial user base is small.
- Users have a reasonably stable internet connection.

## 3. Functional Requirements

### 3.1 Accounts (ACC)

- **FR-ACC-01** The system shall let a visitor register with an email address and a password. Each email address may be registered only once.
- **FR-ACC-02** The system shall let a registered user log in with their email address and password, and log out.
- **FR-ACC-03** The system shall let a user set a username. Usernames shall be unique.
- **FR-ACC-04** The system shall store passwords only as secure hashes, never as plain text.
- **FR-ACC-05** Temporarily and permanently banned users shall still be able to log in.

### 3.2 Dashboard and statistics (DSH)

- **FR-DSH-01** The dashboard shall show the user's streak, available Streak Saves, wins, participation count, problems solved and account status.
- **FR-DSH-02** The dashboard shall show the current server time next to the streak.
- **FR-DSH-03** Wins shall start at 0 and increase by 1 for each round in which the user finishes in first place, including a shared first place.
- **FR-DSH-04** Participation count shall increase by 1 for each valid participation.
- **FR-DSH-05** Problems solved shall increase by the number of problems the user solved in a round. A problem counts at most once per round.
- **FR-DSH-06** Statistics for a round shall be updated exactly once, when the round ends.
- **FR-DSH-07** A temporarily banned user shall see the ban reason and the expiry date and time. A permanently banned user shall see the ban reason.
- **FR-DSH-08** A user shall be able to view their own profile and statistics.

### 3.3 Streaks (STR)

- **FR-STR-01** A user's streak shall increase by 1 for each server day on which they have at least one valid participation. Several valid participations on the same day count once.
- **FR-STR-02** A server day without a valid participation is a missed day. A missed day shall reset the streak to 0 unless it is covered by a Streak Save.
- **FR-STR-03** A user shall earn one Streak Save each time their streak reaches a multiple of 30 days.
- **FR-STR-04** Streak Saves shall accumulate without limit.
- **FR-STR-05** When a user returns after one or more missed days, the system shall offer to cover each missed day with one Streak Save. Saves are only used when the user manually activates them.
- **FR-STR-06** Missed days must be covered before the user's next valid participation. If the user makes a valid participation while missed days are still uncovered, the streak shall reset, and that participation starts a new streak.
- **FR-STR-07** A user may use several Streak Saves to cover several consecutive missed days.
- **FR-STR-08** Server days on which the user is temporarily banned shall count as neither participated nor missed. The streak pauses and resumes from the day after the ban ends, whatever the length of the ban.
- **FR-STR-09** A permanently banned user's streak shall stay frozen at its value when the ban was issued.

### 3.4 Round system (RND)

- **FR-RND-01** At most one round per mode shall be waiting or running at any time. Each mode has its own lane and timer.
- **FR-RND-02** The system shall support these round modes:

| Duration | Problems |
| --- | --: |
| 10 minutes | 2 |
| 15 minutes | 3 |
| 20 minutes | 4 |
| 25 minutes | 5 |
| 30 minutes | 6 |

- **FR-RND-03** A new round shall start in a waiting state. Its timer shall start when the second participant joins.
- **FR-RND-04** A round with fewer than two participants shall wait indefinitely.
- **FR-RND-05** A running round shall end when its duration has elapsed or when an admin ends it.
- **FR-RND-06** When a round ends, the system shall automatically create the next round of the same mode in the waiting state.
- **FR-RND-07** A user may join a round only if they are logged in, have Programmer status, and the server is not under maintenance.
- **FR-RND-08** An eligible user may join a waiting or running round at any time before it ends.
- **FR-RND-09** The join button shall be green when the user can join, yellow when the server is under maintenance, and red when the user is temporarily or permanently banned.
- **FR-RND-10** The first time a user joins a round, the system shall record their join time. This record shall never be reset or deleted during that round.
- **FR-RND-11** Each participant's clock shall run from their own join time.
- **FR-RND-12** A participant who leaves or disconnects keeps their round entry. They may rejoin while the round is running, their progress is preserved, and their clock keeps running while they are away.
- **FR-RND-13** A round entry shall count as a valid participation only if the user solved at least one problem by the end of the round.
- **FR-RND-14** A kicked participant shall not be able to rejoin that round, and their result for that round shall not count.
- **FR-RND-15** If an admin ends a round early, rankings shall be calculated from the problems solved up to that moment, and statistics shall be updated normally.
- **FR-RND-16** When a round ends, participants who are still connected shall be moved automatically into the next round of the same mode. Disconnected users shall not be moved.
- **FR-RND-17** A user shall be active in only one lane at a time. Switching lanes keeps the earlier round entry and clock.
- **FR-RND-18** A running round has one shared end time. A late joiner gets only the remaining time.

### 3.5 Problems and submissions (SUB)

- **FR-SUB-01** Each problem shall have a statement, a set of hidden test cases (input and expected output), a time limit and a memory limit. The defaults are 2 seconds and 256 MB per test case, adjustable per problem.
- **FR-SUB-02** v1 shall accept submissions in Python only.
- **FR-SUB-03** A submitted program shall read each test case's input from standard input and print its answer to standard output. The system shall compare the output with the expected output.
- **FR-SUB-04** A submission shall be Accepted only if it passes all test cases.
- **FR-SUB-05** A rejected submission shall show one of these verdicts: Wrong Answer, Time Limit Exceeded, Runtime Error.
- **FR-SUB-06** The system shall never reveal hidden test case data to users.
- **FR-SUB-07** Submissions shall be placed in a queue and judged in the order they were received.
- **FR-SUB-08** A submission's time shall be the moment the user clicked Submit, not the moment judging finished.
- **FR-SUB-09** Once a problem is accepted for a user, later submissions to it shall not change its solve time.
- **FR-SUB-10** Only participants with a round entry who have not been kicked may submit, and only while the round is running.
- **FR-SUB-11** A submission received before the round ends shall be judged and counted. Final rankings and statistics shall wait until all such submissions are judged.

### 3.6 Ranking and winners (RNK)

- **FR-RNK-01** Participants shall be ranked first by the number of problems solved, highest first.
- **FR-RNK-02** Participants who solved the same number of problems shall be ranked by last-solve time, lowest first.
- **FR-RNK-03** Participants equal on both shall share the same rank.
- **FR-RNK-04** All participants in first place shall be winners. Only valid participations can win.
- **FR-RNK-05** v1 shall not apply any penalty for wrong submissions.

### 3.7 Moderation (MOD)

- **FR-MOD-01** An admin shall be able to temporarily ban a user for 1, 3, 7 or 30 days.
- **FR-MOD-02** An admin shall be able to permanently ban a user, including directly for severe offences such as slurs, hate speech or hateful usernames.
- **FR-MOD-03** An admin shall be able to unban a user, reverse an incorrect ban, and restore a user to Programmer status.
- **FR-MOD-04** A temporary ban shall expire automatically, returning the user to Programmer status.
- **FR-MOD-05** The number of temporary bans shall never trigger a permanent ban automatically. Permanent bans are always an admin's decision.
- **FR-MOD-06** An admin shall be required to enter a reason for every ban, unban and kick.
- **FR-MOD-07** The system shall keep a moderation log recording the admin, the affected user, the action, the reason and the timestamp of every moderation action.
- **FR-MOD-08** The moderation log shall be visible only to admins. Users see only their own current ban (FR-DSH-07).
- **FR-MOD-09** Users shall not be able to appeal a ban.
- **FR-MOD-10** A permanently banned account shall not be deleted.

### 3.8 Administrator round controls (ADM)

- **FR-ADM-01** An admin shall be able to create and edit problems.
- **FR-ADM-02** An admin shall be able to start a round in a mode only when no round of that mode is running.
- **FR-ADM-03** An admin shall be able to end a running round.
- **FR-ADM-04** An admin shall be able to kick a participant from a running round.
- **FR-ADM-05** An admin shall be able to ban and unban participants during a round.
- **FR-ADM-06** An admin shall be able to put the server into and out of maintenance mode.
- **FR-ADM-07** An admin shall be able to take part in rounds.

## 4. Non-Functional Requirements

Non-functional requirements describe qualities the system must have, rather than features.

### 4.1 Security

- **NFR-SEC-01** Passwords shall be hashed using Django's built-in password hashing.
- **NFR-SEC-02** Admin pages and actions shall be accessible only to admins.
- **NFR-SEC-03** Ban and eligibility checks shall be enforced on the server. A red join button is only a visual hint; a banned user must be rejected even if they send the request directly.
- **NFR-SEC-04** Submitted code shall run in isolation. It must not be able to read or change the server's files, database or secrets, or affect other users.
- **NFR-SEC-05** Submitted code shall be stopped when it exceeds its time or memory limit, so it cannot freeze the server.

### 4.2 Fairness and integrity

- **NFR-FAIR-01** All times used for ranking shall come from the server's clock, never from the user's device.
- **NFR-FAIR-02** Statistics shall never be incremented twice for the same round.

### 4.3 Usability

- **NFR-USE-01** Verdicts shall be shown to the user in plain language.
- **NFR-USE-02** The current server time shall be visible wherever day boundaries matter (FR-DSH-02).

### 4.4 Maintainability

- **NFR-MNT-01** All code shall be kept in Git and pushed to GitHub.
- **NFR-MNT-02** Core rules (ranking, streaks, eligibility) shall be covered by automated tests that reference the requirement IDs they verify.
- **NFR-MNT-03** The database layer shall go through Django's ORM so SQLite can later be replaced without rewriting application logic.

## 5. Out of Scope for v1

These ideas were discussed and deliberately postponed:

- Languages other than Python.
- Penalties for wrong submissions.
- AI-based detection of guessed solutions.
- Per-user timezones.
- Ban appeals.
- More than one active round of the same mode.

## 6. Open Items for Review

While drafting, I found gaps that our discussion did not settle. Each needs a decision from the project owner before the SRS is final.

1. **Choosing the next round's mode.** Resolved in v0.2: same mode (FR-RND-06).
2. **Admin "start round".** If the next round is always created automatically, what exactly does an admin starting a round mean (FR-ADM-02)? Starting a waiting round without a second participant, or choosing its mode?
3. **The first participant's clock.** The first person to join a waiting round may wait a long time before anyone else joins. Does their clock start at their join time or when the round starts? And can they see the problems while waiting?
4. **What a Streak Save does.** Does a covered day add 1 to the streak, or only stop it from resetting?
5. **Not enough Saves.** If a user missed more days than they have Saves, the streak resets anyway. Should they be prevented from spending Saves in that case?
6. **Memory limit verdict.** FR-SUB-05 has no verdict for exceeding the memory limit. Add "Memory Limit Exceeded", or report it as a Runtime Error?
7. **Banned during a round.** If an admin bans someone mid-round (FR-ADM-05), is their round treated like a kick?
8. **Leaderboard.** The testing notes mention a leaderboard and a runner-up count. Is there a global leaderboard, a per-round results page, or both? Is the runner-up statistic part of v1?
9. **Editing problems mid-round.** Can an admin edit a problem that is in the running round? If so, what happens to submissions already judged?
10. **Safe code execution.** How submitted code is isolated (NFR-SEC-04), and whether PythonAnywhere supports it, will be settled in system design.
