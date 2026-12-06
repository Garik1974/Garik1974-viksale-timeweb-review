<?php
/** Scoped form dependencies; included only for listing form/location routes. */
declare(strict_types=1);

// The original form validator reads feature/tariff values through tariff().
// Keep the fallback scoped to the site's settings table and never guess a paid rule.
if (!function_exists('tariff')) {
    function tariff(string $key, $default = null) {
        static $cache=[];
        if (array_key_exists($key,$cache)) return $cache[$key];
        try {
            $st=db()->prepare('SELECT v FROM vs_settings WHERE k = ? LIMIT 1');
            $st->execute([$key]); $value=$st->fetchColumn();
            return $cache[$key]=$value===false?$default:$value;
        } catch (Throwable $error) { return $cache[$key]=$default; }
    }
}

// No external map provider has been enabled for this release.
if (!function_exists('vsLocKey')) {
    function vsLocKey(string $type): string { return ''; }
}
if (!function_exists('vsLocCity')) {
    function vsLocCity(string $name): ?array {
        $name = trim($name);
        if ($name === '' || mb_strlen($name) > 80) return null;
        $st = db()->prepare('SELECT id,name,lat,lng FROM cities WHERE name = ? ORDER BY id LIMIT 2');
        $st->execute([$name]); $rows = $st->fetchAll(PDO::FETCH_ASSOC);
        // A name shared by several cities is not enough to select a location.
        if (count($rows) !== 1) return null;
        $c = $rows[0];
        return ['id'=>(int)$c['id'],'name'=>(string)$c['name'],
            'lat'=>$c['lat']===null?null:(float)$c['lat'], 'lng'=>$c['lng']===null?null:(float)$c['lng']];
    }
}
if (!function_exists('vsLocCities')) {
    function vsLocCities(): array {
        return db()->query('SELECT name FROM cities GROUP BY name HAVING COUNT(*) = 1 ORDER BY name LIMIT 300')->fetchAll(PDO::FETCH_COLUMN);
    }
}
if (!function_exists('vsLocServiceCategories')) {
    function vsLocServiceCategories(): array {
        require_once $_SERVER['DOCUMENT_ROOT'] . '/lib/listings/VsListingForm.php';
        [$nodes] = vsfTree(); $ids = [];
        foreach ($nodes as $id=>$node) {
            $path = vsfAncestry($nodes,$id);
            if (!$path) continue;
            $root = $path[count($path)-1];
            if ($root['slug'] === 'uslugi') $ids[] = (int)$id;
        }
        return $ids;
    }
}
if (!function_exists('vsLocIsService')) {
    function vsLocIsService(?int $categoryId): bool {
        return $categoryId !== null && in_array($categoryId,vsLocServiceCategories(),true);
    }
}
