using System;
using UnityEngine;

namespace Branch.Gameplay
{
    /// <summary>Saved comfort choices. The shoulder side lives here and nowhere on the HUD.</summary>
    public static class BranchPlayerSettings
    {
        private const string ShoulderKey = "branch.rightShoulder";
        private const string MotionKey = "branch.reducedCameraMotion";

        public static event Action Changed;

        public static bool RightShoulder
        {
            get => PlayerPrefs.GetInt(ShoulderKey, 1) != 0;
            set => Save(ShoulderKey, value);
        }

        public static bool ReducedCameraMotion
        {
            get => PlayerPrefs.GetInt(MotionKey, 0) != 0;
            set => Save(MotionKey, value);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => Changed = null;

        private static void Save(string key, bool value)
        {
            PlayerPrefs.SetInt(key, value ? 1 : 0);
            PlayerPrefs.Save();
            Changed?.Invoke();
        }
    }
}
