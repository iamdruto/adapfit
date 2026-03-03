import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import SwiperClient from "./SwiperClient";

export default async function SwiperPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  return (
    <div>
      <div className="page-header">
        <div className="page-title">Food Swiper</div>
        <div className="page-subtitle">Swipe right = like, left = nope, up = meh</div>
      </div>
      <SwiperClient />
    </div>
  );
}
