using System;

namespace Kalyeah
{
    public enum MatchPhase { Buy, Action, Planted, Break, Over }
    public enum RoundEnd { None, BridgeCracked, KeepersOut, BreakersOut, TimeUp, Pulled }
    public enum SplitterState { Ground, Carried, Planted, Pulled, Cracked }

    public sealed class MatchPlayer
    {
        public int Id, Team, Tansan, Armor, Kills, Deaths;
        public int Health;
        public bool Alive;
        /// <summary>What this player paid for armor in this Buy Phase, and the armor they had before it.</summary>
        public int PaidForArmor, ArmorBefore;
    }

    /// <summary>
    /// The rules of a match as in the Kalyeah doc, tab Mechanics. Knows nothing of Unity: places and distances are checked by
    /// the caller, so the same code runs in the game and in Tests/Rules. Players 0-4 are team 0, 5-9 are team 1.
    /// </summary>
    public sealed class KalyeahMatch
    {
        public const int TeamSize = 5, WinsNeeded = 7, HalfRounds = 6, RegulationRounds = 12, MaxRounds = 17;
        public const float BuyTime = 30, LongBuyTime = 45, ActionTime = 100, CrackTime = 45, BreakTime = 5, PlantTime = 4, PullTime = 7, PullCheckpoint = 3.5f;
        public const int StartTansan = 500, MaxTansan = 2000, OvertimeTansan = 1200, WinPay = 750, KillPay = 50, PlantPay = 100, SurvivorPay = 250;
        public const int LitePrice = 300, LiteArmor = 25, FullPrice = 600, FullArmor = 50, FullHealth = 100;
        static readonly int[] LossPay = { 450, 550, 650 };

        public readonly MatchPlayer[] Players = new MatchPlayer[TeamSize * 2];
        public readonly int[] Score = new int[2];
        readonly int[] m_LossStreak = new int[2];
        readonly int[] m_SetWins = new int[2];
        readonly int m_FirstBreakers;

        public MatchPhase Phase { get; private set; }
        /// <summary>Seconds left in the phase. After a plant: seconds until the Bridge cracks.</summary>
        public float TimeLeft { get; private set; }
        public int Round { get; private set; }
        public RoundEnd LastEnd { get; private set; }
        public int LastWinner { get; private set; } = -1;
        /// <summary>Team that won the match, -1 while it runs.</summary>
        public int Winner { get; private set; } = -1;

        public SplitterState Splitter { get; private set; }
        public int Carrier { get; private set; } = -1;
        /// <summary>Who plants or pulls now, -1 for nobody.</summary>
        public int Worker { get; private set; } = -1;
        public float Work { get; private set; }
        float m_SavedPull;
        bool m_PlantedThisRound;

        public event Action RoundStarted, PhaseChanged, SplitterChanged;
        public event Action<RoundEnd, int> RoundEnded;
        public event Action<int, int> Eliminated; // victim, by whom (-1: nobody)

        public KalyeahMatch(int firstBreakers)
        {
            m_FirstBreakers = firstBreakers;
            for (int i = 0; i < Players.Length; i++)
                Players[i] = new MatchPlayer { Id = i, Team = i / TeamSize };
            StartRound(1);
        }

        /// <summary>Which team breaks in a round. Sides: rounds 1-6, swapped 7-12 and the first overtime set, swapped back for the second set and Sudden Death.</summary>
        public int BreakersIn(int round) => round > HalfRounds && round <= RegulationRounds + 2 ? 1 - m_FirstBreakers : m_FirstBreakers;
        public int Breakers => BreakersIn(Round);
        public bool IsBreaker(int player) => Players[player].Team == Breakers;
        public bool Overtime => Round > RegulationRounds;
        public bool SuddenDeath => Round == MaxRounds;
        public bool CanAct => Phase == MatchPhase.Action || Phase == MatchPhase.Planted;

        static bool FirstOfPart(int r) => r == 1 || r == HalfRounds + 1 || r == 13 || r == 15 || r == MaxRounds;

        void StartRound(int round)
        {
            Round = round;
            bool newHalf = round == 1 || round == HalfRounds + 1;
            if (newHalf)
                m_LossStreak[0] = m_LossStreak[1] = 0;
            if (round == 13 || round == 15)
                m_SetWins[0] = m_SetWins[1] = 0;
            foreach (MatchPlayer p in Players)
            {
                if (newHalf) { p.Tansan = StartTansan; p.Armor = 0; }
                if (Overtime) p.Tansan = OvertimeTansan;
                p.Alive = true;
                p.Health = FullHealth;
                p.PaidForArmor = 0;
                p.ArmorBefore = p.Armor;
            }
            Splitter = SplitterState.Ground;
            Carrier = Worker = -1;
            Work = m_SavedPull = 0;
            m_PlantedThisRound = false;
            LastEnd = RoundEnd.None;
            SetPhase(MatchPhase.Buy, FirstOfPart(round) ? LongBuyTime : BuyTime);
            RoundStarted?.Invoke();
            SplitterChanged?.Invoke();
        }

        void SetPhase(MatchPhase phase, float time)
        {
            Phase = phase;
            TimeLeft = time;
            PhaseChanged?.Invoke();
        }

        public void Tick(float dt)
        {
            if (Phase == MatchPhase.Over)
                return;
            TimeLeft -= dt;
            if (TimeLeft > 0)
                return;
            switch (Phase)
            {
                case MatchPhase.Buy: SetPhase(MatchPhase.Action, ActionTime); break;
                case MatchPhase.Action: End(RoundEnd.TimeUp, 1 - Breakers); break;
                case MatchPhase.Planted:
                    Splitter = SplitterState.Cracked;
                    SplitterChanged?.Invoke();
                    End(RoundEnd.BridgeCracked, Breakers);
                    break;
                case MatchPhase.Break: StartRound(Round + 1); break;
            }
        }

        // ---- Buy Phase

        /// <summary>Tap on an armor: buys it, or sells it back if it was bought in this Buy Phase.</summary>
        public bool TapArmor(int player, bool full)
        {
            MatchPlayer p = Players[player];
            if (Phase != MatchPhase.Buy)
                return false;
            int price = full ? FullPrice : LitePrice, armor = full ? FullArmor : LiteArmor;
            bool sell = p.PaidForArmor == price;
            // one armor at a time: the other one bought in this phase goes back first
            int money = p.Tansan + p.PaidForArmor;
            if (sell) { p.Tansan = money; p.Armor = p.ArmorBefore; p.PaidForArmor = 0; return true; }
            if (money < price || p.ArmorBefore >= armor)
                return false;
            p.Tansan = money - price;
            p.Armor = armor;
            p.PaidForArmor = price;
            return true;
        }

        void Pay(MatchPlayer p, int amount)
        {
            p.Tansan = Math.Min(MaxTansan, p.Tansan + amount);
        }

        // ---- Hits

        /// <summary>Armor takes the damage first. No damage to teammates. Returns what was taken off armor and health.</summary>
        public int Hit(int victim, int by, int damage)
        {
            MatchPlayer v = Players[victim];
            if (!CanAct || !v.Alive || damage <= 0 || (by >= 0 && Players[by].Team == v.Team))
                return 0;
            int a = Math.Min(v.Armor, damage), h = Math.Min(v.Health, damage - a);
            v.Armor -= a;
            v.Health -= h;
            if (v.Health == 0)
                Eliminate(v, by);
            return a + h;
        }

        void Eliminate(MatchPlayer v, int by)
        {
            v.Alive = false;
            v.Armor = 0;
            v.Deaths++;
            if (by >= 0) { Players[by].Kills++; Pay(Players[by], KillPay); }
            StopWork(v.Id);
            Drop(v.Id);
            Eliminated?.Invoke(v.Id, by);
            if (AliveIn(v.Team) > 0)
                return;
            if (v.Team != Breakers)
                End(RoundEnd.KeepersOut, Breakers);
            else if (Phase == MatchPhase.Action)
                End(RoundEnd.BreakersOut, 1 - Breakers);
            // a planted Splitter still cracks the Bridge without Breakers, unless it is pulled
        }

        public int AliveIn(int team)
        {
            int n = 0;
            foreach (MatchPlayer p in Players)
                if (p.Team == team && p.Alive) n++;
            return n;
        }

        // ---- Splitter

        public bool PickUp(int player)
        {
            if (Splitter != SplitterState.Ground || !IsBreaker(player) || !Players[player].Alive || (Phase != MatchPhase.Buy && Phase != MatchPhase.Action))
                return false;
            Splitter = SplitterState.Carried;
            Carrier = player;
            SplitterChanged?.Invoke();
            return true;
        }

        public bool Drop(int player)
        {
            if (Splitter != SplitterState.Carried || Carrier != player)
                return false;
            StopWork(player);
            Splitter = SplitterState.Ground;
            Carrier = -1;
            SplitterChanged?.Invoke();
            return true;
        }

        /// <summary>Call every frame while the carrier holds the button in a Bridge Area. True once it stands.</summary>
        public bool HoldPlant(int player, float dt)
        {
            if (Phase != MatchPhase.Action || Carrier != player)
                return false;
            if (Worker != player) { Worker = player; Work = 0; }
            Work += dt;
            if (Work < PlantTime)
                return false;
            Worker = Carrier = -1;
            Work = 0;
            Splitter = SplitterState.Planted;
            m_PlantedThisRound = true;
            foreach (MatchPlayer p in Players)
                if (p.Team == Breakers) Pay(p, PlantPay);
            SetPhase(MatchPhase.Planted, CrackTime);
            SplitterChanged?.Invoke();
            return true;
        }

        /// <summary>Call every frame while a Keeper holds the button at the Splitter. Half of the pull is kept when let go.</summary>
        public bool HoldPull(int player, float dt)
        {
            if (Phase != MatchPhase.Planted || IsBreaker(player) || !Players[player].Alive || (Worker >= 0 && Worker != player))
                return false;
            if (Worker != player) { Worker = player; Work = m_SavedPull; }
            Work += dt;
            if (Work >= PullCheckpoint)
                m_SavedPull = PullCheckpoint;
            if (Work < PullTime)
                return false;
            Worker = -1;
            Work = 0;
            Splitter = SplitterState.Pulled;
            SplitterChanged?.Invoke();
            End(RoundEnd.Pulled, 1 - Breakers);
            return true;
        }

        public void StopWork(int player)
        {
            if (Worker != player)
                return;
            Worker = -1;
            Work = 0;
        }

        // ---- End of a round

        void End(RoundEnd how, int winner)
        {
            int loser = 1 - winner, breakers = Breakers;
            LastEnd = how;
            LastWinner = winner;
            Worker = -1;
            Work = 0;
            Score[winner]++;
            m_LossStreak[winner] = 0;
            int loss = LossPay[Math.Min(m_LossStreak[loser], LossPay.Length - 1)];
            m_LossStreak[loser]++;
            foreach (MatchPlayer p in Players)
            {
                // who hid instead of playing for the Bridge gets less
                bool flat = p.Alive && p.Team == loser && (p.Team == breakers ? !m_PlantedThisRound : how == RoundEnd.BridgeCracked);
                Pay(p, p.Team == winner ? WinPay : flat ? SurvivorPay : loss);
            }
            if (Overtime)
            {
                m_SetWins[winner]++;
                if (SuddenDeath || m_SetWins[winner] == 2)
                    Winner = winner;
            }
            else if (Score[winner] == WinsNeeded)
                Winner = winner;
            SetPhase(Winner >= 0 ? MatchPhase.Over : MatchPhase.Break, Winner >= 0 ? 0 : BreakTime);
            RoundEnded?.Invoke(how, winner);
        }
    }
}
