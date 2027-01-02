// dotnet run --project Tests/Rules : every rule of a match, without Unity. Ends with code 1 if a line fails.
using System;
using System.Linq;
using Kalyeah;

int bad = 0;
void Is(string what, object got, object want) { bool ok = Equals(got, want); if (!ok) bad++; Console.WriteLine($"{(ok ? "ok  " : "FAIL")} {what}: {got}{(ok ? "" : ", should be " + want)}"); }
void Wait(KalyeahMatch m, float s) { for (float t = 0; t < s - .01f; t += .05f) m.Tick(.05f); }
void Skip(KalyeahMatch m) { var p = m.Phase; int r = m.Round; for (int i = 0; i < 4000 && m.Phase == p && m.Round == r; i++) m.Tick(.05f); }
int First(KalyeahMatch m, bool breaker) => m.Players.First(p => p.Alive && m.IsBreaker(p.Id) == breaker).Id;
void Out(KalyeahMatch m, int team) { int by = m.Players.First(p => p.Team != team).Id; foreach (var p in m.Players.Where(p => p.Team == team && p.Alive).ToArray()) m.Hit(p.Id, by, 500); }
void Plant(KalyeahMatch m) { int b = First(m, true); m.PickUp(b); for (int i = 0; i < 200 && !m.HoldPlant(b, .05f); i++) { } }
KalyeahMatch Live(int breakers = 0) { var m = new KalyeahMatch(breakers); Skip(m); return m; }
// plays one round so that the team wins, by elimination
void Win(KalyeahMatch m, int team) { if (m.Phase == MatchPhase.Break) Skip(m); if (m.Phase == MatchPhase.Buy) Skip(m); Out(m, 1 - team); }
KalyeahMatch Play(string wins) { var m = new KalyeahMatch(0); foreach (char c in wins) Win(m, c - '0'); return m; }

// ends of a round
{ var m = Live(); Wait(m, 99); Is("clock still runs at 99 s", m.Phase, MatchPhase.Action); Wait(m, 1.1f); Is("time up", (m.LastEnd, m.LastWinner), (RoundEnd.TimeUp, 1)); }
{ var m = Live(); Out(m, 1); Is("Keepers out", (m.LastEnd, m.LastWinner), (RoundEnd.KeepersOut, 0)); }
{ var m = Live(); Out(m, 0); Is("Breakers out before a plant", (m.LastEnd, m.LastWinner), (RoundEnd.BreakersOut, 1)); }
{ var m = Live(); Plant(m); Is("planted", (m.Phase, m.TimeLeft), (MatchPhase.Planted, 45f)); Out(m, 0); Is("goes on without Breakers", m.Phase, MatchPhase.Planted); Wait(m, 45.1f); Is("cracks", (m.LastEnd, m.LastWinner), (RoundEnd.BridgeCracked, 0)); }
{ var m = Live(); Plant(m); Out(m, 1); Is("Keepers out after a plant", (m.LastEnd, m.LastWinner), (RoundEnd.KeepersOut, 0)); }
{ var m = Live(); Plant(m); int k = First(m, false); float t = 0; while (!m.HoldPull(k, .05f)) t += .05f; Is("pull takes 7 s", Math.Abs(t - 7) < .11f, true); Is("pulled", (m.LastEnd, m.LastWinner), (RoundEnd.Pulled, 1)); }

// Splitter
{ var m = Live(); Is("Keeper can't pick it up", m.PickUp(5), false); m.PickUp(2); m.Hit(2, 5, 500); Is("drops with its carrier", (m.Splitter, m.Carrier), (SplitterState.Ground, -1)); Is("another Breaker takes it", m.PickUp(3), true); Is("and can drop it", m.Drop(3), true);
  m.PickUp(3); m.HoldPlant(3, 3.9f); m.StopWork(3); m.HoldPlant(3, .2f); Is("plant starts over when let go", m.Phase, MatchPhase.Action); m.HoldPlant(3, 3.9f); Is("plant done", m.Phase, MatchPhase.Planted);
  m.HoldPull(5, 3.4f); m.StopWork(5); m.HoldPull(5, .01f); Is("no checkpoint before 3.5 s", m.Work < 1, true); m.HoldPull(5, 3.6f); Is("a second Keeper can't pull at the same time", m.HoldPull(6, 5), false); m.Hit(5, 0, 10); Is("damage does not stop it", m.Worker, 5); m.StopWork(5); Is("half is kept", m.HoldPull(6, 3.6f), true); }
{ var m = Live(); Wait(m, 97); m.PickUp(0); m.HoldPlant(0, 3f); Wait(m, 3.1f); Is("a plant not finished in time is lost", m.LastEnd, RoundEnd.TimeUp); }
{ var m = Live(); Plant(m); Wait(m, 40); m.HoldPull(5, 5); Wait(m, 5.1f); Is("a pull not finished in time is lost", m.LastEnd, RoundEnd.BridgeCracked); }
{ var m = new KalyeahMatch(0); m.PickUp(0); Is("no plant in the Buy Phase", m.HoldPlant(0, 9), false); Is("no damage in the Buy Phase", m.Hit(5, 0, 50), 0); }

// hits and armor
{ var m = new KalyeahMatch(0); m.TapArmor(5, false); Skip(m); Is("no damage to teammates", m.Hit(1, 0, 25), 0); int n = 0; while (m.Players[6].Alive) { m.Hit(6, 0, 25); n++; } Is("4 body shots", n, 4); n = 0; while (m.Players[5].Alive) { m.Hit(5, 0, 25); n++; } Is("5 with Lite armor", n, 5); Is("50 for each kill", m.Players[0].Tansan, 600); }

// buying
{ var m = new KalyeahMatch(0); var p = m.Players[0]; Is("full armor is too dear at the start", m.TapArmor(0, true), false); m.TapArmor(0, false); Is("Lite bought", (p.Tansan, p.Armor), (200, 25)); m.TapArmor(0, false); Is("sold for the full price", (p.Tansan, p.Armor), (500, 0));
  p.Tansan = 700; m.TapArmor(0, false); m.TapArmor(0, true); Is("Lite changed for Full", (p.Tansan, p.Armor), (100, 50)); Skip(m); Is("nothing to buy later", m.TapArmor(0, true), false); }

// pay
{ var m = Live(); Wait(m, 101); Is("Breakers who hid get 250", m.Players[0].Tansan, 750); Is("winners get 750", m.Players[5].Tansan, 1250); }
{ var m = Live(); m.Hit(5, 0, 500); Plant(m); Wait(m, 46); Is("plant 100, win 750, kill 50", m.Players[0].Tansan, 1400); Is("plant 100, win 750", m.Players[1].Tansan, 1350); Is("Keeper out gets loss pay", m.Players[5].Tansan, 950); Is("Keeper alive gets 250", m.Players[6].Tansan, 750); }
{ var m = Live(); Plant(m); while (!m.HoldPull(5, .05f)) { } Is("Breakers alive after a plant get loss pay", m.Players[0].Tansan, 1050); }
{ var m = new KalyeahMatch(0); int b = 0; foreach (int want in new[] { 450, 550, 650, 650 }) { b = m.Players[5].Tansan; Win(m, 0); Is("loss pay", Math.Min(m.Players[5].Tansan - b, want), Math.Min(want, 2000 - b)); foreach (var p in m.Players) p.Tansan = 0; } Win(m, 1); foreach (var p in m.Players) p.Tansan = 0; Win(m, 0); Is("loss pay starts over after a win", m.Players[5].Tansan, 450); }
{ var m = Play("0000"); Is("never more than 2,000", m.Players.Max(p => p.Tansan), 2000); }
{ var m = new KalyeahMatch(0); m.TapArmor(0, false); m.TapArmor(5, false); Win(m, 0); Skip(m); Is("survivors keep armor, others lose it", (m.Players[0].Armor, m.Players[5].Armor, m.Players[5].Health), (25, 0, 100)); }

// halves, overtime, Sudden Death
{ var m = Play("000000"); Is("6-0 is not over", m.Winner, -1); m.Players[0].Armor = 50; Skip(m); Is("sides swap after round 6", (m.Breakers, m.Round), (1, 7)); Is("money and gear start over", (m.Players[0].Tansan, m.Players[0].Armor), (500, 0)); Is("45 s to buy", m.TimeLeft, 45f); Win(m, 1); Is("loss pay starts over at half-time", m.Players[0].Tansan, 950 + 0); Win(m, 0); Is("7 wins", (m.Winner, m.Score[0], m.Phase), (0, 7, MatchPhase.Over)); m.Tick(99); Is("stays over", m.Round, 8); }
{ var m = new KalyeahMatch(0); Is("45 s in round 1", m.TimeLeft, 45f); Win(m, 0); Is("5 s break", m.TimeLeft, 5f); Skip(m); Is("30 s in round 2", m.TimeLeft, 30f); }
string tie = "010101010101";
{ var m = Play(tie); Skip(m); Is("6-6 goes to overtime on second-half sides", (m.Overtime, m.Breakers, m.Round), (true, 1, 13)); Is("1,200 for everyone", m.Players.All(p => p.Tansan == 1200), true); Is("45 s", m.TimeLeft, 45f); Win(m, 0); Is("one win is not enough", m.Winner, -1); Skip(m); Is("still second-half sides, 30 s, 1,200", (m.Breakers, m.TimeLeft, m.Players[0].Tansan), (1, 30f, 1200)); Win(m, 0); Is("both rounds of a set win", (m.Winner, m.Score[0], m.Round), (0, 8, 14)); }
{ var m = Play(tie + "01"); Skip(m); Is("second set: sides swap, 45 s", (m.Breakers, m.TimeLeft, m.Round), (0, 45f, 15)); Win(m, 1); Is("1 from each set is no win", m.Winner, -1); Win(m, 1); Is("second set won", (m.Winner, m.Round), (1, 16)); }
{ var m = Play(tie + "0110"); Is("two tied sets", m.Winner, -1); Skip(m); Is("Sudden Death on the sides of set 2", (m.SuddenDeath, m.Breakers, m.TimeLeft, m.Players[3].Tansan), (true, 0, 45f, 1200)); Win(m, 1); Is("it decides", (m.Winner, m.Round, m.Phase), (1, 17, MatchPhase.Over)); }
// every match by chance, every way to end a round
{ var r = new Random(1); int most = 0, over = 0, sd = 0; for (int g = 0; g < 2000; g++) { var m = new KalyeahMatch(r.Next(2)); while (m.Winner < 0 && m.Round < 30) { Skip(m); switch (r.Next(5)) { case 0: Out(m, 0); break; case 1: Out(m, 1); break; case 2: Skip(m); break; case 3: Plant(m); Skip(m); break; case 4: Plant(m); m.HoldPull(First(m, false), 7); break; } if (m.Phase == MatchPhase.Break) Skip(m); if (m.Players.Any(p => p.Tansan < 0 || p.Tansan > 2000)) bad++; } most = Math.Max(most, m.Round); if (m.Overtime) over++; if (m.SuddenDeath) sd++; if (m.Score[0] + m.Score[1] != m.Round) bad++; } Is("longest of 2,000 matches", most, 17); Console.WriteLine($"     {over} went to overtime, {sd} to Sudden Death"); }
Console.WriteLine(bad == 0 ? "ALL RULES PASS" : bad + " FAILED"); return bad == 0 ? 0 : 1;
