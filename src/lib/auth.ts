import NextAuth from "next-auth";
import Google from "next-auth/providers/google";
import { getDb } from "./db";

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID!,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET!,
    }),
  ],
  callbacks: {
    async signIn({ user, account }) {
      if (!account || account.provider !== "google") return false;
      const sql = getDb();

      // Upsert user
      const existing = await sql`
        SELECT id FROM users WHERE email = ${user.email!}
      `;

      if (existing.length === 0) {
        await sql`
          INSERT INTO users (id, name, email, image)
          VALUES (${account.providerAccountId}, ${user.name}, ${user.email}, ${user.image})
        `;
      } else {
        await sql`
          UPDATE users SET name = ${user.name}, image = ${user.image}
          WHERE email = ${user.email!}
        `;
      }

      // Upsert account link
      await sql`
        INSERT INTO accounts (id, "userId", type, provider, "providerAccountId",
          access_token, refresh_token, expires_at, token_type, scope, id_token)
        VALUES (
          ${account.providerAccountId},
          ${existing.length > 0 ? existing[0].id as string : account.providerAccountId},
          ${account.type}, ${account.provider}, ${account.providerAccountId},
          ${account.access_token || null}, ${account.refresh_token || null},
          ${account.expires_at || null}, ${account.token_type || null},
          ${account.scope || null}, ${account.id_token || null}
        )
        ON CONFLICT (provider, "providerAccountId")
        DO UPDATE SET access_token = ${account.access_token || null},
          refresh_token = ${account.refresh_token || null},
          expires_at = ${account.expires_at || null}
      `;

      return true;
    },
    async session({ session, token }) {
      if (token.sub) {
        const sql = getDb();
        const rows = await sql`SELECT id FROM users WHERE email = ${session.user?.email}`;
        if (rows.length > 0) {
          session.user.id = rows[0].id as string;
        }
      }
      return session;
    },
    async jwt({ token, user }) {
      if (user) {
        token.id = user.id;
      }
      return token;
    },
  },
  pages: {
    signIn: "/login",
  },
  session: {
    strategy: "jwt",
  },
});

export async function getSessionUser(request?: Request) {
  const session = await auth();
  if (!session?.user?.id) return null;
  return session.user;
}
