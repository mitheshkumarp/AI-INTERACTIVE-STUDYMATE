# Test Results: AI StudyMate

Test document: `IT_Operations_Study_Notes.pdf` (10 pages, 32 chunks)

Settings: chunk size 800, overlap 100, MiniLM embeddings, ChromaDB, distance limit `MAX_DISTANCE = 0.85`, Gemini model `gemini-3.5-flash-lite`

## 1. Grounded Q&A (manual tests in the app)

| # | Question | Expected | Top distance | Result |
|---|---|---|---|---|
| 1 | What is a Starter GPO? | Answer from page 3 | not recorded | Pass |
| 2 | What are the five FSMO roles? | Five roles, page 8 | 0.43 | Pass |
| 3 | What is the difference between POP3 and IMAP? | Differences, page 4 | 0.44 | Pass |
| 4 | What is the LSDOU processing order? | Local, Site, Domain, OU (page 2) | 0.76 | Pass |
| 5 | What is the default account lockout threshold? | 5 attempts, page 10 | 0.52 | Pass after prompt fix |
| 6 | Who won the 2011 cricket world cup? | Not in the notes | 0.92 | Pass |
| 7 | What is the capital of France? | Not in the notes | 0.87 | Pass |
| 8 | How do I set up Kubernetes autoscaling? | Not in the notes | 0.71 | Pass |

## 2. Backend check with the real Gemini key (`python test_live.py`)

| Step | What it checks | Result |
|---|---|---|
| 1 | Process the PDF (extract, chunk, store) | Pass: 10 pages, 32 chunks |
| 2 | Question the PDF answers | Pass: FSMO roles answered from page 8 |
| 3 | Unrelated question | Pass: blocked by the distance filter |
| 4 | Whole-document summary | Pass: overview, key points and revision points |
| 5 | Quiz | Pass: valid questions, each with 4 options and a correct answer |
| 6 | Flashcards | Pass: cards with a front, back, topic and page |
| 7 | Topic-wise summaries | Pass: topics with a summary and key points |
| 8 | SQLite progress | Pass: attempt saved and topics read back |

Result: 8 of 8 steps passed.

## 3. Findings and fixes

- **Incomplete answer (question 5):** the first answer gave only the note that lockout is not configured by default and missed the value of 5 attempts. Fixed by adding prompt rules to include specific values and to mention conflicting statements.
- **Citations:** sources first listed every chunk sent to the model. Fixed by asking the model to report the pages it actually used.
- **Distance limit:** a distance limit alone cannot separate every unrelated question. Kubernetes (0.71) scored closer than the valid LSDOU question (0.76). The strict prompt is the second layer that returns "not in the uploaded notes".
- **Slow responses:** search takes about 0.2 seconds. The wait is the Gemini call, which depends on answer length and the network. Retries were shortened and the prompt asks for short answers.

## 4. Known limitations

- Scanned PDFs without text are not supported yet.
- The summaries, quiz and flashcards use up to about 30,000 characters of the PDF.
- The free Gemini tier has rate limits, so busy periods can slow responses.
- So far only one PDF has been used for testing.
