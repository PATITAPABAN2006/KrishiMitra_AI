import api from "./api";

export async function getFarmerProfile() {
  const res = await api.get("/farmers/profile/");
  return res.data;
}

export async function updateFarmerProfile(payload) {
  const res = await api.patch("/farmers/profile/", payload);
  return res.data;
}