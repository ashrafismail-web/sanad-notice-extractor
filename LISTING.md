# Listing copy (English-first)

## Title
Sanad Notice Extractor — Arabic School Notices to Deadlines & Parent Messages

## Short description (≤160 chars)
Turn Arabic/English school notices into structured deadlines, actions and
teacher-approved parent messages. Deterministic, privacy-safe, no storage.

## Long description
School notices arrive as Arabic paragraphs. Agents and school systems need
structure. Sanad Notice Extractor is a deterministic MCP/API tool that reads
one Arabic or English school notice and returns:

- Category: exam, fees, trip, meeting, homework, holiday, document, event
- Dates with Arabic + English weekday, including Arabic month names,
  Arabic-Indic digits (٠١٢٣) and relative days (اليوم / غداً)
- Times (24h), AED amounts, classes, locations
- Actions: pay, sign, bring, submit, attend, register, reply, prepare
- Items to bring, ambiguity/past-date warnings, confidence score
- Arabic + English parent-message drafts — always flagged
  `needs_human_review`, because a teacher approves before anything is sent

Privacy first: detected phone numbers, emails and ID-like numbers are
redacted from the output. The service stores nothing and logs no notice text.

Built from Sanad AI, a teacher-support agent demonstrated in a paid 3-day
teacher AI course (28–30 Dec 2026). Prototype stage; demo data only.
No users or revenue claimed.

## Tags
arabic, education, school, teacher, parent-communication, nlp, extraction,
uae, gulf, deadlines, mcp, api

## Example call
Input: `اختبار الرياضيات للصف 5-A يوم 15/01/2027 الساعة 9 صباحاً، يرجى إحضار قلم وآلة حاسبة.`
Output (abridged): category `exam`, date `2027-01-15` (Friday / الجمعة),
time `09:00`, actions `[bring, prepare]`, items `[قلم, آلة حاسبة]`,
plus Arabic and English parent-message drafts.

## Category / audience
Education · Productivity · Arabic NLP. Buyers: AI-agent builders serving
Arabic-speaking schools, edtech platforms, school-admin automation teams.
