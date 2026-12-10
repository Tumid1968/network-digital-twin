// Builds the editable report (.docx) from report_source.md.
// Usage (from deliverables/build, with the npm packages "docx" available):
//   node build_report.js
// Then export_pdfs.ps1 updates the table of contents in Word and exports the PDF.

const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, PageBreak, Footer, Header, PageNumber,
  TableOfContents, LevelFormat, TabStopType, ExternalHyperlink,
} = require("docx");

const HERE = __dirname;
const OUT = path.resolve(HERE, "..", "report", "Predicting_Mean_Packet_Delay_with_a_Network_Digital_Twin.docx");
const SRC = fs.readFileSync(path.join(HERE, "report_source.md"), "utf8").split(/\r?\n/);

const TITLE = "Predicting Mean Packet Delay with a Network Digital Twin";
const TEAM_FILE = JSON.parse(fs.readFileSync(path.join(HERE, "team.json"), "utf8"));
const TEAM_NAMES = TEAM_FILE.members.map((m) => m.name).join(", ");
// Repository link from team.json: a clickable hyperlink once the URL is known, a placeholder until then.
const REPO_URL = TEAM_FILE.repository && TEAM_FILE.repository.url;
if (REPO_URL && !/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+$/.test(REPO_URL)) throw new Error(`unexpected repository URL: ${REPO_URL}`);
const BODY_FONT = "Calibri";
const HEAD_FONT = "Cambria";
const CONTENT_W = 9638; // A4 (11906 DXA) minus 2 x 1134 DXA margins

// ---------- inline markup: **bold**, *italic*, [[PLACEHOLDER]], c_s², x_i subscripts ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|\[\[[^\]]+\]\])/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(...subRuns(text.slice(last, m.index), base));
    const tok = m[0];
    if (tok.startsWith("**")) out.push(...subRuns(tok.slice(2, -2), { ...base, bold: true }));
    else if (tok.startsWith("[[")) out.push(new TextRun({ ...base, text: tok.slice(2, -2), bold: true, highlight: "yellow" }));
    else out.push(...subRuns(tok.slice(1, -1), { ...base, italics: true }));
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(...subRuns(text.slice(last), base));
  return out;
}

// "c_s²" -> c + subscript s + ²; "end_(i−1)" -> subscript (i−1); "start_i" -> subscript i
function subRuns(text, base, math = false) {
  const out = [];
  // in prose only "c_s" (as in c_s²) is a subscript; in equations x_i and x_(...) are too
  const re = math ? /_\(([^)]+)\)|_([A-Za-z0-9])/g : /(?<=c)_(s)(?=²)|(?<=M)\^(X)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ ...base, text: text.slice(last, m.index) }));
    out.push(new TextRun({ ...base, text: m[1] || m[2] || m[0].slice(1), subScript: !m[0].startsWith("^"), superScript: m[0].startsWith("^") }));
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push(new TextRun({ ...base, text: text.slice(last) }));
  return out;
}

function para(text, opts = {}) {
  return new Paragraph({ children: runs(text, opts.run || {}), spacing: { after: 120, line: 276 },
    alignment: opts.align || AlignmentType.JUSTIFIED, ...opts.para });
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}

const thin = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const borders = { top: thin, bottom: thin, left: thin, right: thin };

function table(rows) {
  const n = rows[0].length;
  // column widths proportional to the longest cell text, with a floor
  const lens = Array.from({ length: n }, (_, j) => Math.max(...rows.map((r) => Math.min((r[j] || "").length, 40)), 6));
  const sum = lens.reduce((a, b) => a + b, 0);
  const widths = lens.map((l) => Math.floor((CONTENT_W * l) / sum));
  widths[n - 1] += CONTENT_W - widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0,
      cantSplit: true,
      children: r.map((cell, j) => new TableCell({
        borders,
        width: { size: widths[j], type: WidthType.DXA },
        shading: i === 0 ? { fill: "DCE6F0", type: ShadingType.CLEAR, color: "auto" } : undefined,
        margins: { top: 50, bottom: 50, left: 80, right: 80 },
        children: [new Paragraph({ spacing: { after: 0 },
          children: runs(cell.trim(), { size: 17, bold: i === 0 }) })],
      })),
    })),
  });
}

function caption(text, keepNext = false) {
  return new Paragraph({ keepNext, spacing: { before: 60, after: 200 },
    children: runs(text, { size: 18, italics: true, color: "404040" }) });
}

// ---------- parse the source ----------
const body = [];
let abstract = "";
let i = 0;
let mode = "main";
while (i < SRC.length) {
  const line = SRC[i];
  if (line.startsWith("::abstract")) { abstract = SRC[i + 1]; i += 2; continue; }
  if (!line.trim()) { i++; continue; }
  if (line.startsWith("# ")) {
    body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(line.slice(2))] }));
  } else if (line.startsWith("## ")) {
    body.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(line.slice(3))] }));
  } else if (line.startsWith("::eq ")) {
    body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 160 },
      children: subRuns(line.slice(5), { font: "Cambria Math", size: 22 }, true) }));
  } else if (line.startsWith("::figure ")) {
    const [file, cap] = line.slice(9).split(" | ");
    const img = pngSize(path.join(HERE, file));
    const wpx = 624; // 6.5 in at 96 px/in
    body.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 40 },
      children: [new ImageRun({ type: "png", data: img.data,
        transformation: { width: wpx, height: Math.round((wpx * img.h) / img.w) },
        altText: { title: cap.split(".")[0], description: cap, name: path.basename(file) } })] }));
    body.push(caption(cap));
  } else if (line.startsWith("::table ")) {
    body.push(caption(line.slice(8), true));
    const rows = [];
    i++;
    while (i < SRC.length && SRC[i].startsWith("|")) {
      rows.push(SRC[i].replace(/^\|/, "").replace(/\|\s*$/, "").split(" | ").map((c) => c.trim()));
      i++;
    }
    body.push(table(rows));
    body.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
    continue;
  } else if (line.startsWith("::refs")) {
    mode = "refs";
    body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("References")] }));
  } else if (line.startsWith("::appendix ")) {
    mode = "appendix";
    body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true,
      children: [new TextRun(line.slice(11))] }));
  } else if (line.startsWith("::code ")) {
    const lastCode = !(SRC[i + 1] || "").startsWith("::code ");
    body.push(new Paragraph({ spacing: { after: lastCode ? 200 : 20 }, indent: { left: 284 },
      children: [new TextRun({ text: line.slice(7), font: "Courier New", size: 17 })] }));
  } else if (line.startsWith("- ")) {
    body.push(new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 80, line: 276 },
      alignment: AlignmentType.LEFT, children: runs(line.slice(2)) }));
  } else if (mode === "refs") {
    body.push(new Paragraph({ spacing: { after: 80 }, indent: { left: 567, hanging: 567 },
      children: runs(line, { size: 20 }) }));
  } else {
    body.push(para(line));
  }
  i++;
}

// ---------- title page, abstract, contents ----------
const titlePage = [
  new Paragraph({ spacing: { before: 2400, after: 240 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: TITLE, font: HEAD_FONT, size: 48, bold: true, color: "1F3B57" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 },
    children: [new TextRun({ text: "Final project report — Topic 18: A Network Digital Twin for Performance Prediction",
      size: 26, color: "404040" })] }),
  ...[["Course", "Network (MESIIN475226), ESILV"],
      ["Instructor", "Dr. Hrishikesh Dutta"],
      ["Group members", TEAM_NAMES],
      ["Source code", REPO_URL || "[[PLACEHOLDER — insert the verified repository or shared-folder URL before submission]]"],
      ["Date", "December 2026"]].map(([k, v]) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: k + ": ", bold: true, size: 22 }),
      ...(k === "Source code" && REPO_URL
        ? [new ExternalHyperlink({ link: REPO_URL, children: [new TextRun({ text: REPO_URL, style: "Hyperlink", size: 22 })] })]
        : runs(v, { size: 22 }))] })),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Abstract")] }),
  para(abstract),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ spacing: { before: 0, after: 120 },
    children: [new TextRun({ text: "Contents", font: HEAD_FONT, size: 28, bold: true, color: "1F3B57" })] }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }),
  new Paragraph({ children: [new PageBreak()] }),
];

const doc = new Document({
  creator: "ESILV Network Topic 18 group",
  title: TITLE,
  description: "Final project report, Topic 18",
  styles: {
    default: { document: { run: { font: BODY_FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: HEAD_FONT, size: 30, bold: true, color: "1F3B57" },
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: HEAD_FONT, size: 25, bold: true, color: "2F5F8A" },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 284 } } } }] }] },
  features: { updateFields: true },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: TITLE, size: 16, color: "808080" })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: ["Page ", PageNumber.CURRENT, " of ", PageNumber.TOTAL_PAGES], size: 16, color: "808080" })] })] }) },
    children: [...titlePage, ...body],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, buf);
  console.log("written", OUT);
});
