using System.Text;
using UnityEngine;

public static class CheckArchFaces
{
    public static string Run()
    {
        var sb = new StringBuilder();
        var arch = GameObject.Find("BRANCH_V3_WorldArt/01_Architecture_1896");
        if (arch != null)
        {
            foreach (Transform t in arch.transform)
            {
                if (t.position.z > -15.5f && t.position.z < -6.0f && t.position.x > -15.0f && t.position.x < 7.0f)
                {
                    var mr = t.GetComponentInChildren<MeshRenderer>();
                    sb.AppendLine($"  {t.name} | pos={t.position:F2} rotY={t.eulerAngles.y:F0} | b={(mr ? $"{mr.bounds.min:F2}..{mr.bounds.max:F2}" : "none")}");
                }
            }
        }
        // Raycast from Z=-22 toward +Z at Y=1.5m for X=-12.6, -8.6, -5.8, -1.8, +1.0, +5.0 against Layer 11 (visual shell)
        int mask = 1 << LayerMask.NameToLayer("CameraCollision");
        foreach (float x in new[] { -12.6f, -8.6f, -5.8f, -1.8f, 1.0f, 5.0f })
        {
            if (Physics.Raycast(new Vector3(x, 1.5f, -20.0f), Vector3.forward, out var hit, 20f, mask))
                sb.AppendLine($"  RAY X={x,5:F1} Y=1.5 -> hit {hit.collider.name} at Z={hit.point.z:F3}");
        }
        return sb.ToString();
    }
}
