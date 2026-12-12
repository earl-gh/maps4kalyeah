using System.Text;
using UnityEngine;

public static class CheckNorthLrt
{
    public static string Run()
    {
        var sb = new StringBuilder();
        foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
        {
            if (mr.name.Contains("NorthLRT") || mr.name.Contains("Vista_Water"))
                sb.AppendLine($"{mr.name} | en={mr.enabled} act={mr.gameObject.activeInHierarchy} layer={mr.gameObject.layer} | b={mr.bounds.min:F2}..{mr.bounds.max:F2} | mat={(mr.sharedMaterial != null ? mr.sharedMaterial.name + " q=" + mr.sharedMaterial.renderQueue : "null")}");
        }
        return sb.ToString();
    }
}
