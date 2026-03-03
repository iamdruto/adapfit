import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getProfile, getGoals } from "@/lib/db";
import ProfileForm from "./ProfileForm";

export default async function ProfilePage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const profile = await getProfile(session.user.id);
  const goals = await getGoals(session.user.id);

  return (
    <div>
      <div className="page-header">
        <div className="page-title">Profile & Goals</div>
        <div className="page-subtitle">Set up your fitness profile and goals</div>
      </div>
      <ProfileForm
        profile={profile as Record<string, unknown> | null}
        goals={goals as Record<string, unknown>[]}
      />
    </div>
  );
}
