// Pure unit tests - no Antigravity required.
import { localPathFromSrc, replyMentionsFile } from "../src/antigravity.mjs";

let failures = 0;
const check = (label, actual, expected) => {
  const ok = actual === expected;
  if (!ok) failures++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}`);
  if (!ok) console.log(`        expected ${JSON.stringify(expected)}\n        actual   ${JSON.stringify(actual)}`);
};

// Agent mode renders the workspace path under the app origin.
check(
  "origin-prefixed windows path",
  localPathFromSrc("https://127.0.0.1:57057/c:/Users/lordr/Downloads/mods/teal_circle.png"),
  "c:/Users/lordr/Downloads/mods/teal_circle.png",
);
check(
  "percent-encoded drive colon",
  localPathFromSrc("https://127.0.0.1:57057/c%3A/Users/lordr/x.png"),
  "c:/Users/lordr/x.png",
);
check(
  "path with spaces",
  localPathFromSrc("https://127.0.0.1:57057/C:/Users/lordr/My%20Art/a%20b.png"),
  "C:/Users/lordr/My Art/a b.png",
);
check("file:// url", localPathFromSrc("file:///C:/tmp/a.png"), "C:/tmp/a.png");
check("bare backslash path", localPathFromSrc(String.raw`C:\tmp\b.png`), String.raw`C:\tmp\b.png`);
check("bare forward-slash path", localPathFromSrc("D:/art/c.png"), "D:/art/c.png");

// Real remote artifacts must NOT be mistaken for local files.
check("remote artifact url", localPathFromSrc("https://cdn.example.com/static/artifacts/abc.png"), null);
check("app-relative asset", localPathFromSrc("https://127.0.0.1:57057/assets/icon.png"), null);
check("data url", localPathFromSrc("data:image/png;base64,AAAA"), null);
check("blob url", localPathFromSrc("blob:https://127.0.0.1:57057/abc-123"), null);
check("empty", localPathFromSrc(""), null);
check("null", localPathFromSrc(null), null);
check("garbage", localPathFromSrc("not a url at all"), null);

// Does the reply name a real file? The strongest signal in agent mode.
check("filename in reply", replyMentionsFile("Worked for 21s\n\nmcp_probe_square.png", "mcp_probe_square.png"), true);
check("case insensitive", replyMentionsFile("Wrote HERO.PNG", "hero.png"), true);
check("filename inside a windows path", replyMentionsFile(String.raw`Wrote C:\Users\me\art\hero.png`, "hero.png"), true);
check("filename with spaces", replyMentionsFile("saved my art (1).png here", "my art (1).png"), true);
check("one of several", replyMentionsFile("made a.png and b.jpg", "b.jpg"), true);
check("unmentioned file", replyMentionsFile("Worked for 2m", "hero.png"), false);
check("different file", replyMentionsFile("wrote a.png", "b.png"), false);
check("empty reply", replyMentionsFile("", "a.png"), false);
check("empty filename", replyMentionsFile("anything", ""), false);

console.log(`\n${failures === 0 ? "ALL UNIT CHECKS PASSED" : `${failures} UNIT CHECK(S) FAILED`}`);
process.exit(failures === 0 ? 0 : 1);
