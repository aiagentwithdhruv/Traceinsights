import { ClustersTable } from "../../components/clusters-table";
import { ClustersOverview } from "../../components/clusters-overview";

export default function ClustersPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Clusters</h1>
      <ClustersOverview />
      <ClustersTable />
    </div>
  );
}
