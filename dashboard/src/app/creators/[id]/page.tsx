import { redirect } from "next/navigation";

export default function CreatorDetailRedirect({ params }: { params: { id: string } }) {
  redirect(`/contacts/${params.id}`);
}
