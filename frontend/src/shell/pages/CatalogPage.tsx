import { Link } from "react-router-dom";
import { ArrowRight, Satellite } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useIdentity } from "@/hooks/useIdentity";
import { navSectionsForPlane } from "../nav";

export default function CatalogPage() {
  const { identity } = useIdentity();
  const sections = navSectionsForPlane(identity.isAdmin)
    .map((section) => ({
      ...section,
      items: section.items.filter((item) => item.path !== "/"),
    }))
    .filter((section) => section.items.length > 0);

  const totalSurfaces = sections.reduce((sum, section) => sum + section.items.length, 0);

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6">
      <div className="flex flex-col gap-4 border-b border-border/60 pb-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight">Aureon Catalog</h1>
            <Badge variant="outline" className="font-mono text-xs">
              {totalSurfaces} surfaces
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground">
            Every surface for deep inspection. The live command deck is the Ship Bridge.
          </p>
        </div>

        <Button asChild size="sm" className="w-fit gap-2">
          <Link to="/">
            <Satellite className="h-4 w-4" />
            Return to Ship Bridge
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {sections.map((section) => (
          <Card key={section.label} className="flex flex-col border-border/70">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="text-base">{section.label}</CardTitle>
                <Badge variant="secondary" className="font-mono text-[11px]">
                  {section.items.length}
                </Badge>
              </div>
              <CardDescription className="text-xs">
                Direct routes into {section.label.toLowerCase()} modules
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-1.5 pt-0">
              {section.items.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    className="group flex items-start gap-3 rounded-lg border border-transparent p-2.5 transition-colors hover:border-border hover:bg-muted/50"
                  >
                    <Icon className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-sm font-medium text-foreground group-hover:text-primary">
                          {item.label}
                        </span>
                        {item.live && (
                          <Badge variant="outline" className="h-4 px-1.5 font-mono text-[10px]">
                            live
                          </Badge>
                        )}
                      </div>
                      <p className="line-clamp-2 text-xs text-muted-foreground">{item.description}</p>
                    </div>
                  </Link>
                );
              })}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
