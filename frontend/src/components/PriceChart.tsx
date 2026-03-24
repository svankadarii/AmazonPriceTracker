"use client";

import { useEffect, useRef } from "react";
import * as d3 from "d3";

interface PricePoint {
  price: number;
  scraped_at: string;
}

interface PriceChartProps {
  data: PricePoint[];
  width?: number;
  height?: number;
}

export default function PriceChart({
  data,
  width = 700,
  height = 350,
}: PriceChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || data.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const margin = { top: 20, right: 30, bottom: 50, left: 60 };
    const innerWidth = width - margin.left - margin.right;
    const innerHeight = height - margin.top - margin.bottom;

    const parsed = data.map((d) => ({
      date: new Date(d.scraped_at),
      price: d.price,
    }));

    const xScale = d3
      .scaleTime()
      .domain(d3.extent(parsed, (d) => d.date) as [Date, Date])
      .range([0, innerWidth]);

    const priceExtent = d3.extent(parsed, (d) => d.price) as [number, number];
    const pricePadding = (priceExtent[1] - priceExtent[0]) * 0.1 || 5;
    const yScale = d3
      .scaleLinear()
      .domain([priceExtent[0] - pricePadding, priceExtent[1] + pricePadding])
      .range([innerHeight, 0]);

    const g = svg
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    // Grid lines
    g.append("g")
      .attr("class", "grid")
      .attr("transform", `translate(0,${innerHeight})`)
      .call(
        d3.axisBottom(xScale).tickSize(-innerHeight).tickFormat(() => "")
      )
      .selectAll("line")
      .attr("stroke", "#e2e8f0")
      .attr("stroke-dasharray", "3,3");

    g.append("g")
      .attr("class", "grid")
      .call(
        d3.axisLeft(yScale).tickSize(-innerWidth).tickFormat(() => "")
      )
      .selectAll("line")
      .attr("stroke", "#e2e8f0")
      .attr("stroke-dasharray", "3,3");

    // Remove domain lines from grid
    g.selectAll(".grid .domain").remove();

    // X axis
    g.append("g")
      .attr("transform", `translate(0,${innerHeight})`)
      .call(
        d3
          .axisBottom(xScale)
          .ticks(Math.min(parsed.length, 8))
          .tickFormat((d) => d3.timeFormat("%b %d")(d as Date))
      )
      .selectAll("text")
      .attr("transform", "rotate(-35)")
      .style("text-anchor", "end")
      .style("font-size", "11px")
      .style("fill", "#64748b");

    // Y axis
    g.append("g")
      .call(d3.axisLeft(yScale).ticks(6).tickFormat((d) => `$${d}`))
      .selectAll("text")
      .style("font-size", "11px")
      .style("fill", "#64748b");

    // Remove axis domain lines
    g.selectAll(".domain").attr("stroke", "#cbd5e1");

    // Area fill
    const area = d3
      .area<{ date: Date; price: number }>()
      .x((d) => xScale(d.date))
      .y0(innerHeight)
      .y1((d) => yScale(d.price))
      .curve(d3.curveMonotoneX);

    g.append("path")
      .datum(parsed)
      .attr("fill", "rgba(37, 99, 235, 0.08)")
      .attr("d", area);

    // Line
    const line = d3
      .line<{ date: Date; price: number }>()
      .x((d) => xScale(d.date))
      .y((d) => yScale(d.price))
      .curve(d3.curveMonotoneX);

    g.append("path")
      .datum(parsed)
      .attr("fill", "none")
      .attr("stroke", "#2563eb")
      .attr("stroke-width", 2.5)
      .attr("d", line);

    // Data points
    g.selectAll(".dot")
      .data(parsed)
      .enter()
      .append("circle")
      .attr("cx", (d) => xScale(d.date))
      .attr("cy", (d) => yScale(d.price))
      .attr("r", 4)
      .attr("fill", "#2563eb")
      .attr("stroke", "#fff")
      .attr("stroke-width", 2);

    // Tooltip
    const tooltip = d3
      .select("body")
      .append("div")
      .attr("class", "d3-tooltip")
      .style("position", "absolute")
      .style("background", "#1e293b")
      .style("color", "#f8fafc")
      .style("padding", "8px 12px")
      .style("border-radius", "6px")
      .style("font-size", "13px")
      .style("pointer-events", "none")
      .style("opacity", 0)
      .style("z-index", "1000")
      .style("box-shadow", "0 4px 12px rgba(0,0,0,0.15)");

    // Invisible overlay circles for hover
    g.selectAll(".hover-dot")
      .data(parsed)
      .enter()
      .append("circle")
      .attr("cx", (d) => xScale(d.date))
      .attr("cy", (d) => yScale(d.price))
      .attr("r", 12)
      .attr("fill", "transparent")
      .attr("cursor", "pointer")
      .on("mouseover", (event, d) => {
        tooltip
          .style("opacity", 1)
          .html(
            `<strong>$${d.price.toFixed(2)}</strong><br/>${d3.timeFormat("%b %d, %Y %I:%M %p")(d.date)}`
          );

        d3.select(event.currentTarget.previousElementSibling)
          .transition()
          .duration(150)
          .attr("r", 6);
      })
      .on("mousemove", (event) => {
        tooltip
          .style("left", event.pageX + 12 + "px")
          .style("top", event.pageY - 28 + "px");
      })
      .on("mouseout", (event) => {
        tooltip.style("opacity", 0);
        d3.select(event.currentTarget.previousElementSibling)
          .transition()
          .duration(150)
          .attr("r", 4);
      });

    return () => {
      d3.selectAll(".d3-tooltip").remove();
    };
  }, [data, width, height]);

  if (data.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-muted text-sm border border-border rounded-lg">
        No price history yet. Re-scrape the product to start tracking prices.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${width} ${height}`}
        className="w-full max-w-[700px]"
        preserveAspectRatio="xMidYMid meet"
      />
    </div>
  );
}
