namespace Kalyeah.Characters.Narda
{
    /// <summary>
    /// Ground speed of the moving clips in metres a second, for the hero at 1.30 m.
    /// Set the playback speed of a clip to Rate(speed of its clip, real speed of the hero) and the feet stay where they land.
    /// </summary>
    public static class NardaClips
    {
        public const float CombatJog = 3.80f, CombatJogBack = 3.80f, Run = 6.25f, CrouchWalk = 1.35f;

        /// <summary>Playback speed for a clip. It stays between 0.6 and 1.35, past that the steps look wrong and the other gear is the right clip.</summary>
        public static float Rate(float clipSpeed, float heroSpeed)
        {
            float r = heroSpeed / clipSpeed;
            return r < .6f ? .6f : r > 1.35f ? 1.35f : r;
        }
    }
}
