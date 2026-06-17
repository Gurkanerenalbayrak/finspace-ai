import { Title, Text } from "@tremor/react";
import type { AuthUser } from "../hooks/useAuth";
import { useARWorklist } from "../hooks/useARWorklist";
import { ARWorklistTable } from "../components/ar/ARWorklistTable";

interface Props {
  user: AuthUser;
}

export function ARPage({ user }: Props) {
  const worklist = useARWorklist();

  return (
    <div className="p-8 space-y-6">
      <div>
        <Title>AR / Tahsilat</Title>
        <Text className="text-gray-500">{user.full_name} · {user.email}</Text>
      </div>

      <ARWorklistTable
        data={worklist.data}
        isLoading={worklist.isLoading}
        isError={worklist.isError}
        onRetry={worklist.refetch}
      />
    </div>
  );
}
