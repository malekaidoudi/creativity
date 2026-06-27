-- AlterTable
ALTER TABLE "users" ADD COLUMN     "avatar_url" VARCHAR(500),
ADD COLUMN     "must_change_password" BOOLEAN NOT NULL DEFAULT true;
