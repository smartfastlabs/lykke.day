import { Navigate } from "@solidjs/router";
import { Component } from "solid-js";

export const MeIndexPage: Component = () => <Navigate href="/me/today" />;

export default MeIndexPage;
