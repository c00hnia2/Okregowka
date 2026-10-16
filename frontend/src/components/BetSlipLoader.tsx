import { BetSlip } from "@/components/BetSlip";
import { getCurrentUser } from "@/lib/session";

export async function BetSlipLoader() {
  const user = await getCurrentUser().catch(() => null);
  return <BetSlip balance={user?.balance ?? null} />;
}
