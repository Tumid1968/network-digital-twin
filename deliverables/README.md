# Final deliverables — Topic 18: Predicting Mean Packet Delay with a Network Digital Twin

| Deliverable | File |
|---|---|
| Report, editable | `report/Predicting_Mean_Packet_Delay_with_a_Network_Digital_Twin.docx` |
| Report, PDF (18 pages, A4) | `report/Predicting_Mean_Packet_Delay_with_a_Network_Digital_Twin.pdf` |
| Slides, editable (8 slides, 16:9, speaker notes in the notes pane) | `slides/Predicting_Mean_Packet_Delay_slides.pptx` |
| Slides, PDF | `slides/Predicting_Mean_Packet_Delay_slides.pdf` |
| Speaker notes with timings (Zoubir, Salmen, Camille, Jad Messoudi) | `slides/speaker_notes.md` |

## Before submission: remaining items

1. **Moodle submission** of the report PDF, done by the group.
2. **Rehearsal.** All four members present. Rehearse with a timer: the notes are estimated at 8.0 min at
   130 words/min (about 8.7 min at 120 words/min), against a limit of 10 min.

**Done.**
- Group members on the title page and slide 1: Zoubir, Salmen, Camille, Jad Messoudi.
- Presentation order in the slides and notes: Zoubir slides 1–2, Salmen 3–4, Camille 5–6,
  Jad Messoudi 7–8.
- The instructor approved the four-person group.
- Source code is published at https://github.com/Tumid1968/network-digital-twin (public). The link
  on the report's title page is clickable. It is read from `build/team.json`, so a rebuild keeps it.

The names and the order come from a single file, `build/team.json`, read by both build scripts and by
`check_claims.py`. A rebuild keeps them.

Nothing has been submitted to Moodle, published or committed.

## Measures

**Report word count: 5,992 words of main text.**
- Counted: body paragraphs and bullet items of sections 1–7.
- Not counted: title page, abstract (216 words), headings, equations, tables, figure and table
  captions, references and appendix.
- A word is a whitespace-separated token containing a letter or a digit.
- To recount: `python deliverables\build\count_words.py`.

**Report structure.** It follows the instructor's required sections:
- problem statement and objectives;
- related concepts and networking background;
- methodology and design choices;
- experimental setup, parameters, assumptions and tools;
- results;
- discussion and interpretation;
- conclusions, limitations and future work.

**Talk duration.** The speaker notes total 1,045 words: about 8.0 min at an assumed 130 words/min,
plus slide changes. The four parts are balanced at 243–271 words each.

## Sources of the numbers

**Data used.** The report, figures and slides use only:
- the delivered results in `results_sprint1/` and `results_sprint2/`;
- the frozen model `results_sprint2/selected_model.json`;
- the original freeze records in `provenance/original_outputs/resultats_sprint2/`.

**Freeze sequence.** The timeline of model freeze, prediction and verification (16:10:45 → 16:11:07 →
16:11:24 → 16:11:32) comes from the original freeze log and the original files.

**Automatic check.** `build/check_claims.py` recomputes key numbers, names and the presentation order from these sources and finds
each of them in the report, the slides and the notes. It also checks that the .pptx notes and
`slides/speaker_notes.md` agree on every slide: speaker, timing and text. At the last build, all
90 checks passed and the notes agreed on 8 of 8 slides.

## Rebuild

From the project folder (PowerShell):

```powershell
.\.venv\Scripts\python.exe deliverables\build\make_report_figures.py   # figures from the CSV files
# Node.js with the npm packages "docx" and "pptxgenjs": run npm install docx pptxgenjs in a folder
# OUTSIDE the repository, then set $env:NODE_PATH to that folder's node_modules. Nothing else is needed:
# the theme colours are written by build_slides.js itself.
node deliverables\build\build_report.js
node deliverables\build\build_slides.js
powershell -ExecutionPolicy Bypass -File deliverables\build\export_pdfs.ps1   # Word/PowerPoint export
python deliverables\build\check_claims.py
python deliverables\build\count_words.py
```

**Build files.**
- `build/report_source.md` is the report text.
- `build/figures/` holds the report and slide figures, drawn from the same CSV files as the
  repository figures, at a printable size.
- PDF export uses Microsoft Word and PowerPoint through COM, which refreshes the table of contents.

**Editing.** If you edit the .docx directly in Word instead of rebuilding, the build script will
not carry your edits over. Either edit `report_source.md` and rebuild, or stop rebuilding.
